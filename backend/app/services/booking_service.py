import logging
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from app.models.bus import Bus
from app.models.booking import Booking
from app.exceptions import BookingError, NotFoundError, AuthError

logger = logging.getLogger(__name__)

def book_ticket(
    db: Session,
    bus_id: int,
    user_id: int,
    passenger_name: str,
    passenger_age: int
) -> Booking:
    """
    Atomically books a ticket for a passenger on a specific bus.

    CONCURRENCY & RACE CONDITIONS DESIGN:
    When two users try to book the last remaining seat on a bus simultaneously:
    1. Request A reads available_seats = 1.
    2. Request B reads available_seats = 1.
    3. Request A decrements and saves (available_seats = 0).
    4. Request B decrements and saves (available_seats = 0 or -1, causing overbooking).

    To prevent this, we use a Pessimistic Locking strategy:
    We execute "SELECT ... FOR UPDATE" by chaining `.with_for_update()` onto the SQLAlchemy query.
    This instructs the database to acquire an exclusive lock on the queried Bus row.
    Any other connection attempting to read or write this row will block until this transaction commits or rolls back.

    SQLITE LIMITATION WARNING:
    In SQLite, `with_for_update()` is syntactically accepted but ignored because SQLite uses 
    database-level locks rather than row-level locks. For production deployments, this code is 
    configured to run against PostgreSQL, which fully respects `SELECT ... FOR UPDATE` row locks.
    In SQLite, concurrent write attempts will raise a 'database is locked' error (OperationalError)
    which we catch and bubble up gracefully.
    """
    logger.info(f"Initiating booking transaction: user_id={user_id}, bus_id={bus_id}")
    
    try:
        # Start a local atomic transaction block.
        # using with_for_update() to lock the row.
        bus = db.query(Bus).filter(Bus.id == bus_id).with_for_update().first()
        
        if not bus:
            logger.warning(f"Booking failed: Bus id={bus_id} not found")
            raise NotFoundError(f"Bus with ID {bus_id} not found")
            
        if not bus.is_active:
            logger.warning(f"Booking failed: Bus id={bus_id} is inactive")
            raise BookingError("This bus service is currently suspended")

        # Check seat availability under the safety of the row lock
        if bus.available_seats <= 0:
            logger.warning(f"Booking failed: Bus id={bus_id} has no seats available (seats={bus.available_seats})")
            raise BookingError("Bus is fully booked")

        # Decrement available seats (guaranteed not to fall below zero due to CHECK constraint and row lock)
        bus.available_seats -= 1
        
        # Create the Booking record
        booking = Booking(
            user_id=user_id,
            bus_id=bus_id,
            passenger_name=passenger_name,
            passenger_age=passenger_age,
            status="Confirmed",
            total_price=bus.price
        )
        
        db.add(booking)
        db.commit()  # Commits the changes atomically, releasing the lock
        db.refresh(booking)
        
        logger.info(f"Booking successful: booking_id={booking.id}, remaining_seats={bus.available_seats}")
        return booking

    except DBAPIError as e:
        db.rollback()
        logger.critical(f"Database concurrency lock failure: {str(e)}")
        raise BookingError("System is busy handling other bookings, please try again.")
    except Exception:
        db.rollback()
        raise


def cancel_ticket(
    db: Session,
    booking_id: int,
    requesting_user_id: int,
    requesting_user_role: str
) -> Booking:
    """
    Cancels a confirmed booking and releases the seat back to the bus inventory.

    OWNERSHIP & AUDITING CONSTRAINTS:
    - Only the user who placed the booking, or an admin, can perform the cancellation.
    - Already cancelled tickets cannot be cancelled again.
    - The status update and the seat increment must be performed in the SAME transaction.
    """
    logger.info(f"Initiating cancellation transaction: booking_id={booking_id}, requester={requesting_user_id}")
    
    # Retrieve the booking
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        logger.warning(f"Cancellation failed: Booking id={booking_id} not found")
        raise NotFoundError(f"Booking with ID {booking_id} not found")

    # Access Control check: Customer can only cancel their own bookings, admins can cancel any
    if booking.user_id != requesting_user_id and requesting_user_role != "admin":
        logger.warning(f"Unauthorized cancellation attempt: user_id={requesting_user_id} tried to cancel booking_id={booking_id}")
        raise AuthError("Not authorized to cancel this booking", status_code=403, error_code="FORBIDDEN")

    # State machine check: prevent double refund / double seat release
    if booking.status == "Cancelled":
        logger.warning(f"Cancellation failed: Booking id={booking_id} is already Cancelled")
        raise BookingError("This booking is already cancelled")

    try:
        # Lock the associated bus row during cancellation to update available seats safely
        bus = db.query(Bus).filter(Bus.id == booking.bus_id).with_for_update().first()
        if not bus:
            raise NotFoundError("Associated bus details not found")

        # Atomic updates
        booking.status = "Cancelled"
        bus.available_seats += 1
        
        db.commit()
        db.refresh(booking)
        
        logger.info(f"Cancellation successful: booking_id={booking.id}, new_available_seats={bus.available_seats}")
        return booking
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to cancel booking: {str(e)}")
        raise BookingError("Could not complete booking cancellation")
