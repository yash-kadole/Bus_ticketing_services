from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, CheckConstraint, func
from sqlalchemy.orm import relationship
from app.database import Base

class Bus(Base):
    __tablename__ = "buses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    origin = Column(String, nullable=False, index=True)
    destination = Column(String, nullable=False, index=True)
    departure_time = Column(DateTime, nullable=False, index=True)
    bus_type = Column(String, nullable=False, index=True)  # "AC", "Non-AC", "Sleeper"
    total_seats = Column(Integer, nullable=False)
    available_seats = Column(Integer, nullable=False)
    price = Column(Float, nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    # Relationship to bookings
    bookings = relationship("Booking", back_populates="bus", cascade="all, delete-orphan")

    # Constraint to prevent overbooking/negative seats at database level
    __table_args__ = (
        CheckConstraint("available_seats >= 0", name="check_available_seats_non_negative"),
    )
