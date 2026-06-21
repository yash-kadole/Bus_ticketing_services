from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field

class BusBase(BaseModel):
    name: str = Field(..., min_length=1)
    origin: str = Field(..., min_length=1)
    destination: str = Field(..., min_length=1)
    departure_time: datetime
    bus_type: Literal["AC", "Non-AC", "Sleeper"]
    total_seats: int = Field(..., gt=0, description="Total capacity must be greater than zero")
    price: float = Field(..., gt=0, description="Ticket price must be positive")

class BusCreate(BusBase):
    pass

class BusUpdate(BaseModel):
    name: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    departure_time: Optional[datetime] = None
    bus_type: Optional[Literal["AC", "Non-AC", "Sleeper"]] = None
    total_seats: Optional[int] = Field(None, gt=0)
    available_seats: Optional[int] = Field(None, ge=0)
    price: Optional[float] = Field(None, gt=0)
    is_active: Optional[bool] = None

class BusOut(BusBase):
    id: int
    available_seats: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
