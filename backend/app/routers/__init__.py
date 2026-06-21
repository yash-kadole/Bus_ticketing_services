from app.routers.auth import router as auth_router
from app.routers.buses import router as buses_router
from app.routers.bookings import router as bookings_router
from app.routers.search import router as search_router
from app.routers.admin import router as admin_router

__all__ = [
    "auth_router",
    "buses_router",
    "bookings_router",
    "search_router",
    "admin_router"
]
