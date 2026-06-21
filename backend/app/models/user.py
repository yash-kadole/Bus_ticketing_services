from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="customer", nullable=False)  # "admin" or "customer"
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    # Relationship to bookings
    bookings = relationship("Booking", back_populates="user", cascade="all, delete-orphan")
