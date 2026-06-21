import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_current_admin
from app.schemas.bus import BusCreate, BusUpdate, BusOut
from app.services import bus_service
from app.models.user import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/buses", tags=["Buses"])

@router.get("", response_model=Dict[str, List[BusOut]])
def list_buses(
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Public endpoint: Lists all active buses.
    Results are returned wrapped in a top-level dictionary key 'buses' to ensure
    consistent API response format (avoiding bare JSON arrays).
    """
    buses = bus_service.get_buses(db, origin=origin, destination=destination, active_only=True)
    return {"buses": buses}

@router.get("/{id}", response_model=BusOut)
def get_bus_detail(id: int, db: Session = Depends(get_db)):
    """
    Public endpoint: Fetches details of a specific bus.
    """
    return bus_service.get_bus(db, id)

@router.post("", response_model=BusOut, status_code=status.HTTP_201_CREATED)
def create_new_bus(
    bus_data: BusCreate,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Admin-only endpoint: Creates a new bus service.
    """
    return bus_service.create_bus(db, bus_data)

@router.put("/{id}", response_model=BusOut)
def update_bus_detail(
    id: int,
    bus_data: BusUpdate,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Admin-only endpoint: Updates details of an existing bus service.
    """
    return bus_service.update_bus(db, id, bus_data)

@router.delete("/{id}", response_model=BusOut)
def delete_bus_service(
    id: int,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Admin-only endpoint: Soft-deletes a bus service by setting `is_active=False`.
    """
    return bus_service.delete_bus(db, id)
