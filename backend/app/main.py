import logging
import time
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

# Initialize logging structure
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)

from app.exceptions import AppError
from app.routers import auth_router, buses_router, bookings_router, search_router, admin_router
from app.database import engine, Base

# Create database tables automatically if migrations are not executed
# (Useful as a fallback, but Alembic will manage it in normal paths)
logger.info("Initializing database schema if not present")
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Bus Ticketing System API",
    description="FastAPI Backend for Bus Ticketing with AI NLP Search",
    version="1.0.0"
)

# Configure CORS Middleware
# Allows React Vite application running on localhost to make API requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request-Response time tracking middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    logger.info(f"{request.method} {request.url.path} completed in {process_time:.2f}ms - Status {response.status_code}")
    return response

# Register API Routers
app.include_router(auth_router)
app.include_router(buses_router)
app.include_router(bookings_router)
app.include_router(search_router)
app.include_router(admin_router)

# Register Global Exception Handlers
@app.exception_handler(AppError)
def handle_app_errors(request: Request, exc: AppError):
    """
    Catches all custom business exceptions and maps them to standard JSON errors.
    Prevents exposing internal system tracebacks to the client.
    """
    logger.warning(f"Business constraint violation: code={exc.error_code}, message='{exc.message}'")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.message,
            "code": exc.error_code
        }
    )

@app.exception_handler(Exception)
def handle_unhandled_exceptions(request: Request, exc: Exception):
    """
    Catches standard Python/Library errors (e.g. database disconnect, syntax errors).
    Masks the details and logs the issue with CRITICAL level.
    """
    logger.critical(f"Unhandled system error occurred: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": True,
            "message": "An unexpected server error occurred. Please try again later.",
            "code": "INTERNAL_SERVER_ERROR"
        }
    )

@app.get("/health")
def health_check():
    """Simple API health check endpoint."""
    return {"status": "healthy"}
