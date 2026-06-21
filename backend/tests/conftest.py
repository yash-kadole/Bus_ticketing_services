import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.main import app
from app.dependencies import get_db
from app.config import settings
from app.models.user import User
from app.models.bus import Bus
from app.models.booking import Booking
from app.services.auth_service import hash_password, create_access_token

# Setup in-memory SQLite database for fast unit testing
TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,  # keep the connection open across queries
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(name="db")
def db_fixture():
    """
    Creates a clean in-memory database schema before each test,
    yields a session, and drops everything afterwards.
    """
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(name="client")
def client_fixture(db):
    """
    Overrides the get_db dependency in the FastAPI application
    to use our testing session, and yields a TestClient.
    """
    def override_get_db():
        try:
            yield db
        finally:
            pass
            
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()

@pytest.fixture(name="admin_user")
def admin_user_fixture(db):
    """Creates a seeded administrator user."""
    admin = User(
        email="admin@kpi.com",
        full_name="Admin User",
        hashed_password=hash_password("admin123"),
        role="admin"
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin

@pytest.fixture(name="customer_user")
def customer_user_fixture(db):
    """Creates a seeded customer user."""
    customer = User(
        email="customer@test.com",
        full_name="Customer User",
        hashed_password=hash_password("password123"),
        role="customer"
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer

@pytest.fixture(name="other_customer_user")
def other_customer_user_fixture(db):
    """Creates a secondary seeded customer user for isolation testing."""
    customer = User(
        email="other@test.com",
        full_name="Other User",
        hashed_password=hash_password("password123"),
        role="customer"
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer

@pytest.fixture(name="admin_token")
def admin_token_fixture(admin_user):
    """Generates a valid JWT access token for the seeded admin."""
    return create_access_token(data={"sub": admin_user.email})

@pytest.fixture(name="customer_token")
def customer_token_fixture(customer_user):
    """Generates a valid JWT access token for the seeded customer."""
    return create_access_token(data={"sub": customer_user.email})

@pytest.fixture(name="other_customer_token")
def other_customer_token_fixture(other_customer_user):
    """Generates a valid JWT access token for the secondary seeded customer."""
    return create_access_token(data={"sub": other_customer_user.email})

@pytest.fixture(name="sample_bus")
def sample_bus_fixture(db):
    """Creates a seeded Bus service."""
    bus = Bus(
        name="Test Express",
        origin="Hyderabad",
        destination="Bangalore",
        departure_time=datetime(2026, 6, 19, 8, 30),  # Fixed Morning: 8:30 AM
        bus_type="AC",
        total_seats=40,
        available_seats=10,
        price=1000.0,
        is_active=True
    )
    db.add(bus)
    db.commit()
    db.refresh(bus)
    return bus

@pytest.fixture(name="fully_booked_bus")
def fully_booked_bus_fixture(db):
    """Creates a seeded Bus service with zero available seats."""
    bus = Bus(
        name="Full Express",
        origin="Hyderabad",
        destination="Bangalore",
        departure_time=datetime(2026, 6, 19, 14, 30),  # Fixed Afternoon: 2:30 PM
        bus_type="Non-AC",
        total_seats=40,
        available_seats=0,
        price=800.0,
        is_active=True
    )
    db.add(bus)
    db.commit()
    db.refresh(bus)
    return bus

@pytest.fixture(name="sample_booking")
def sample_booking_fixture(db, customer_user, sample_bus):
    """Creates a seeded Confirmed Booking record linked to customer_user."""
    booking = Booking(
        user_id=customer_user.id,
        bus_id=sample_bus.id,
        passenger_name="Jane Doe",
        passenger_age=24,
        status="Confirmed",
        total_price=sample_bus.price
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking
