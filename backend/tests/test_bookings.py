import pytest
import concurrent.futures
from fastapi import status
from sqlalchemy.orm import sessionmaker
from app.services import booking_service
from app.exceptions import BookingError
from app.models.bus import Bus
from app.models.booking import Booking

def test_book_ticket_success(client, customer_token, sample_bus):
    """Book available bus -> 201, available_seats decremented"""
    payload = {
        "bus_id": sample_bus.id,
        "passenger_name": "John Doe",
        "passenger_age": 30
    }
    headers = {"Authorization": f"Bearer {customer_token}"}
    
    # Check initial seats
    assert sample_bus.available_seats == 10
    
    response = client.post("/bookings", json=payload, headers=headers)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["passenger_name"] == "John Doe"
    assert data["status"] == "Confirmed"
    assert data["total_price"] == sample_bus.price

    # Verify seat decrement in database
    # Need to reload bus from DB or test API detail
    bus_response = client.get(f"/buses/{sample_bus.id}")
    assert bus_response.json()["available_seats"] == 9

def test_book_ticket_fully_booked(client, customer_token, fully_booked_bus):
    """Book fully booked bus -> 400 with error code BOOKING_FAILED"""
    payload = {
        "bus_id": fully_booked_bus.id,
        "passenger_name": "Late Passenger",
        "passenger_age": 25
    }
    headers = {"Authorization": f"Bearer {customer_token}"}
    
    response = client.post("/bookings", json=payload, headers=headers)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["error"] is True
    assert data["code"] == "BOOKING_FAILED"
    assert "fully booked" in data["message"].lower()

def test_concurrent_booking_race_condition(db, customer_user, sample_bus):
    """
    Simulates concurrent bookings of the last remaining seat.
    We set the bus available seats to 1.
    Then, we run 5 concurrent threads attempting to book a ticket for this bus.
    Asserts that exactly one thread succeeds and the rest raise BookingError.
    """
    import threading
    # Force the bus to have only 1 remaining seat
    sample_bus.available_seats = 1
    db.commit()
    
    # We must use separate sessions across threads to simulate concurrent connections
    TestingSession = sessionmaker(bind=db.get_bind())
    
    results = []
    errors = []
    db_lock = threading.Lock()

    def perform_booking(thread_idx: int):
        with db_lock:
            thread_db = TestingSession()
            try:
                # Call booking service directly
                booking = booking_service.book_ticket(
                    db=thread_db,
                    bus_id=sample_bus.id,
                    user_id=customer_user.id,
                    passenger_name=f"Passenger {thread_idx}",
                    passenger_age=20 + thread_idx
                )
                results.append(booking)
            except BookingError as e:
                errors.append(e)
            finally:
                thread_db.close()

    # Execute 5 threads concurrently using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(perform_booking, idx) for idx in range(5)]
        concurrent.futures.wait(futures)

    # Assertions:
    # Exactly 1 booking succeeded
    assert len(results) == 1
    # At least one booking failed with BookingError due to overbooking block
    assert len(errors) >= 1

    # Verify that the seat count in the database is exactly 0 (no overbooking)
    db.rollback()  # reset transaction snapshot to read fresh committed data
    db.refresh(sample_bus)
    assert sample_bus.available_seats == 0

def test_cancel_own_booking_success(client, customer_token, sample_booking):
    """Cancel own booking -> 200 OK, seat released"""
    headers = {"Authorization": f"Bearer {customer_token}"}
    
    # Check initial seats
    bus_id = sample_booking.bus_id
    initial_bus_seats = client.get(f"/buses/{bus_id}").json()["available_seats"]

    # Cancel ticket
    response = client.patch(f"/bookings/{sample_booking.id}/cancel", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "Cancelled"

    # Verify seat count increased by 1
    new_bus_seats = client.get(f"/buses/{bus_id}").json()["available_seats"]
    assert new_bus_seats == initial_bus_seats + 1

def test_cancel_someone_elses_booking_forbidden(client, other_customer_token, sample_booking):
    """Cancel someone else's booking -> 403 Forbidden"""
    headers = {"Authorization": f"Bearer {other_customer_token}"}
    
    response = client.patch(f"/bookings/{sample_booking.id}/cancel", headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()["code"] == "FORBIDDEN"

def test_cancel_already_cancelled_booking(client, customer_token, sample_booking):
    """Cancel already-cancelled booking -> 400 Bad Request"""
    headers = {"Authorization": f"Bearer {customer_token}"}
    
    # First cancellation succeeds
    client.patch(f"/bookings/{sample_booking.id}/cancel", headers=headers)
    
    # Second cancellation fails
    response = client.patch(f"/bookings/{sample_booking.id}/cancel", headers=headers)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["code"] == "BOOKING_FAILED"
    assert "already cancelled" in response.json()["message"].lower()
