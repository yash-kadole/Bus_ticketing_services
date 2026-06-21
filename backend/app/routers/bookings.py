import logging
from typing import List, Dict
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_current_user
from app.schemas.booking import BookingCreate, BookingOut
from app.services import booking_service
from app.models.user import User
from app.models.booking import Booking

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/bookings", tags=["Bookings"])

@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    booking_data: BookingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Creates a new ticket booking for the authenticated customer.
    Runs atomically using row-level locking.
    """
    return booking_service.book_ticket(
        db,
        bus_id=booking_data.bus_id,
        user_id=current_user.id,
        passenger_name=booking_data.passenger_name,
        passenger_age=booking_data.passenger_age
    )

@router.get("/me", response_model=Dict[str, List[BookingOut]])
def get_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves all bookings made by the authenticated customer.
    Results wrapped in a dictionary to prevent top-level arrays.
    """
    bookings = db.query(Booking).filter(Booking.user_id == current_user.id).order_by(Booking.booked_at.desc()).all()
    return {"bookings": bookings}

@router.patch("/{id}/cancel", response_model=BookingOut)
def cancel_booking(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Cancels an existing booking, releasing the seat.
    Customers can cancel only their own bookings; admins can cancel any booking.
    """
    return booking_service.cancel_ticket(
        db,
        booking_id=id,
        requesting_user_id=current_user.id,
        requesting_user_role=current_user.role
    )
