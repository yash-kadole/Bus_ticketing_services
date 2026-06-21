from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.schemas.bus import BusOut

class BookingCreate(BaseModel):
    bus_id: int
    passenger_name: str = Field(..., min_length=1)
    passenger_age: int = Field(..., gt=0, description="Passenger age must be positive")

class BookingOut(BaseModel):
    id: int
    user_id: int
    bus_id: int
    passenger_name: str
    passenger_age: int
    status: str  # "Confirmed" or "Cancelled"
    booked_at: datetime
    total_price: float
    bus: Optional[BusOut] = None

    class Config:
        from_attributes = True
