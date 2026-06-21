import logging
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.bus import Bus
from app.schemas.bus import BusCreate, BusUpdate
from app.exceptions import NotFoundError

logger = logging.getLogger(__name__)

def get_buses(
    db: Session,
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    active_only: bool = True
) -> List[Bus]:
    """
    Retrieves buses from the database with optional filters.
    If active_only is True, filters out soft-deleted/inactive buses.
    """
    query = db.query(Bus)
    if active_only:
        query = query.filter(Bus.is_active == True)
    if origin:
        query = query.filter(Bus.origin.ilike(f"%{origin}%"))
    if destination:
        query = query.filter(Bus.destination.ilike(f"%{destination}%"))
    
    return query.all()

def get_bus(db: Session, bus_id: int) -> Bus:
    """
    Fetches a single bus by its primary key.
    Raises NotFoundError if the bus is missing.
    """
    bus = db.query(Bus).filter(Bus.id == bus_id).first()
    if not bus:
        logger.warning(f"Bus not found: id={bus_id}")
        raise NotFoundError(f"Bus with ID {bus_id} not found")
    return bus

def create_bus(db: Session, bus_data: BusCreate) -> Bus:
    """
    Creates a new bus record. Sets available_seats to total_seats by default.
    """
    logger.info(f"Creating new bus: {bus_data.name}")
    db_bus = Bus(
        name=bus_data.name,
        origin=bus_data.origin,
        destination=bus_data.destination,
        departure_time=bus_data.departure_time,
        bus_type=bus_data.bus_type,
        total_seats=bus_data.total_seats,
        available_seats=bus_data.total_seats,  # starts fully available
        price=bus_data.price,
        is_active=True
    )
    db.add(db_bus)
    db.commit()
    db.refresh(db_bus)
    return db_bus

def update_bus(db: Session, bus_id: int, bus_data: BusUpdate) -> Bus:
    """
    Updates fields on an existing bus.
    If total_seats is changed, we adjust available_seats based on seats already booked.
    """
    db_bus = get_bus(db, bus_id)
    update_dict = bus_data.model_dump(exclude_unset=True)
    
    # If updating capacity, compute new available seats based on current occupancy
    if "total_seats" in update_dict and update_dict["total_seats"] != db_bus.total_seats:
        booked_seats = db_bus.total_seats - db_bus.available_seats
        new_total = update_dict["total_seats"]
        new_available = new_total - booked_seats
        if new_available < 0:
            new_available = 0  # clamp to 0
        db_bus.available_seats = new_available
        db_bus.total_seats = new_total
        del update_dict["total_seats"]

    for key, value in update_dict.items():
        setattr(db_bus, key, value)
        
    db.commit()
    db.refresh(db_bus)
    logger.info(f"Updated bus: id={bus_id}")
    return db_bus

def delete_bus(db: Session, bus_id: int) -> Bus:
    """
    Soft deletes a bus by setting is_active=False.
    Keeps historical booking data consistent without deleting rows.
    """
    db_bus = get_bus(db, bus_id)
    db_bus.is_active = False
    db.commit()
    db.refresh(db_bus)
    logger.info(f"Soft deleted bus: id={bus_id}")
    return db_bus
