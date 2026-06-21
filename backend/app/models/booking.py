from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base

class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    bus_id = Column(Integer, ForeignKey("buses.id", ondelete="CASCADE"), nullable=False)
    passenger_name = Column(String, nullable=False)
    passenger_age = Column(Integer, nullable=False)
    status = Column(String, default="Confirmed", nullable=False)  # "Confirmed" or "Cancelled"
    booked_at = Column(DateTime, server_default=func.now(), nullable=False)
    total_price = Column(Float, nullable=False)

    # Relationships back to User and Bus
    user = relationship("User", back_populates="bookings")
    bus = relationship("Bus", back_populates="bookings")
