import logging
from datetime import datetime, time
from typing import Dict, Any, List
from fastapi import APIRouter, Depends
from sqlalchemy import func, and_
from sqlalchemy.sql.functions import concat
from sqlalchemy.orm import Session

from app.dependencies import get_db, get_current_admin
from app.models.user import User
from app.models.bus import Bus
from app.models.booking import Booking
from app.schemas.booking import BookingOut

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])

@router.get("/dashboard", response_model=Dict[str, Any])
def get_dashboard_stats(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """
    Returns high-level statistics for the admin dashboard.
    Uses pure SQL-level aggregations via SQLAlchemy functions to guarantee scalability.
    """
    logger.info(f"Admin {admin.email} fetching dashboard statistics")
    
    # Calculate daily date boundaries
    today_start = datetime.combine(datetime.now().date(), time.min)
    today_end = datetime.combine(datetime.now().date(), time.max)

    # 1. Total bookings today (Confirmed only)
    total_bookings_today = db.query(func.count(Booking.id)).filter(
        Booking.booked_at >= today_start,
        Booking.booked_at <= today_end,
        Booking.status == "Confirmed"
    ).scalar() or 0

    # 2. Revenue today (Confirmed only)
    revenue_today = db.query(func.sum(Booking.total_price)).filter(
        Booking.booked_at >= today_start,
        Booking.booked_at <= today_end,
        Booking.status == "Confirmed"
    ).scalar() or 0.0

    # 3. Total revenue all time (Confirmed only)
    total_revenue_all_time = db.query(func.sum(Booking.total_price)).filter(
        Booking.status == "Confirmed"
    ).scalar() or 0.0

    # 4. Total active buses
    total_active_buses = db.query(func.count(Bus.id)).filter(
        Bus.is_active == True
    ).scalar() or 0

    # 5. Buses by occupancy (Active only)
    # occupancy_pct = (booked seats / total_seats) * 100
    # where booked seats = total_seats - available_seats
    occupancy_expr = func.round(
        100.0 * (Bus.total_seats - Bus.available_seats) / Bus.total_seats, 2
    )
    buses_occupancy_db = db.query(
        Bus.id.label("bus_id"),
        Bus.name.label("name"),
        concat(Bus.origin, " → ", Bus.destination).label("route"),
        Bus.total_seats.label("total_seats"),
        Bus.available_seats.label("available_seats"),
        occupancy_expr.label("occupancy_pct")
    ).filter(
        Bus.is_active == True
    ).order_by(occupancy_expr.desc()).all()

    buses_by_occupancy = [
        {
            "bus_id": row.bus_id,
            "name": row.name,
            "route": row.route,
            "total_seats": row.total_seats,
            "available_seats": row.available_seats,
            "occupancy_pct": float(row.occupancy_pct or 0.0)
        }
        for row in buses_occupancy_db
    ]

    # 6. Top routes (ranked by count of Confirmed bookings)
    route_expr = concat(Bus.origin, " → ", Bus.destination)
    top_routes_db = db.query(
        route_expr.label("route"),
        func.count(Booking.id).label("booking_count")
    ).join(Bus, Booking.bus_id == Bus.id)\
     .filter(Booking.status == "Confirmed")\
     .group_by(Bus.origin, Bus.destination)\
     .order_by(func.count(Booking.id).desc())\
     .limit(5).all()

    top_routes = [
        {"route": row.route, "booking_count": row.booking_count}
        for row in top_routes_db
    ]

    # 7. Recent bookings (last 5 confirmed bookings)
    recent_bookings_db = db.query(Booking).filter(
        Booking.status == "Confirmed"
    ).order_by(Booking.booked_at.desc()).limit(5).all()

    # We manually validate/serialize through Pydantic to match response_model
    recent_bookings = [
        BookingOut.model_validate(booking).model_dump()
        for booking in recent_bookings_db
    ]

    return {
        "total_bookings_today": total_bookings_today,
        "revenue_today": float(revenue_today),
        "total_revenue_all_time": float(total_revenue_all_time),
        "total_active_buses": total_active_buses,
        "buses_by_occupancy": buses_by_occupancy,
        "top_routes": top_routes,
        "recent_bookings": recent_bookings
    }
