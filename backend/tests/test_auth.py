import pytest
from fastapi import status

def test_register_customer_success(client):
    """Register with valid data -> 201 Created"""
    payload = {
        "email": "register@test.com",
        "password": "securepassword123",
        "full_name": "Test Passenger"
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "register@test.com"
    assert data["role"] == "customer"  # check it forces customer
    assert "id" in data
    assert "password" not in data  # verify hash is not returned

def test_register_duplicate_email(client, customer_user):
    """Register duplicate email -> 400 Bad Request"""
    payload = {
        "email": customer_user.email,
        "password": "newpassword123",
        "full_name": "Duplicate Name"
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["error"] is True
    assert data["code"] == "REGISTRATION_FAILED"

def test_login_valid_credentials(client, customer_user):
    """Login valid credentials -> 200 OK with token"""
    payload = {
        "email": customer_user.email,
        "password": "password123"
    }
    response = client.post("/auth/login", json=payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] == "customer"
    assert data["email"] == customer_user.email

def test_login_wrong_password(client, customer_user):
    """Login wrong password -> 401 Unauthorized"""
    payload = {
        "email": customer_user.email,
        "password": "wrongpassword"
    }
    response = client.post("/auth/login", json=payload)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    data = response.json()
    assert data["error"] is True

def test_access_protected_route_without_token(client):
    """Access protected route without token -> 401 Unauthorized"""
    response = client.get("/bookings/me")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
