import pytest
from datetime import datetime, timedelta
from fastapi import status

def test_admin_create_bus_success(client, admin_token):
    """Admin can create bus -> 201 Created"""
    payload = {
        "name": "Super Express",
        "origin": "Mumbai",
        "destination": "Pune",
        "departure_time": (datetime.now() + timedelta(days=1)).isoformat(),
        "bus_type": "AC",
        "total_seats": 40,
        "price": 500.0
    }
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = client.post("/buses", json=payload, headers=headers)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["name"] == "Super Express"
    assert data["available_seats"] == 40
    assert data["is_active"] is True

def test_customer_create_bus_forbidden(client, customer_token):
    """Customer cannot create bus -> 403 Forbidden"""
    payload = {
        "name": "Illegal Express",
        "origin": "Mumbai",
        "destination": "Pune",
        "departure_time": (datetime.now() + timedelta(days=1)).isoformat(),
        "bus_type": "AC",
        "total_seats": 40,
        "price": 500.0
    }
    headers = {"Authorization": f"Bearer {customer_token}"}
    response = client.post("/buses", json=payload, headers=headers)
    assert response.status_code == status.HTTP_403_FORBIDDEN

def test_get_bus_list_active_only(client, db, sample_bus):
    """Get bus list returns only active buses"""
    # Create an inactive bus
    from app.models.bus import Bus
    inactive_bus = Bus(
        name="Inactive Bus",
        origin="Hyderabad",
        destination="Bangalore",
        departure_time=datetime.now() + timedelta(days=1),
        bus_type="Non-AC",
        total_seats=30,
        available_seats=30,
        price=700.0,
        is_active=False
    )
    db.add(inactive_bus)
    db.commit()

    response = client.get("/buses")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "buses" in data
    buses = data["buses"]
    
    # Assert only active bus is in the list
    assert len(buses) == 1
    assert buses[0]["id"] == sample_bus.id
    assert buses[0]["name"] == sample_bus.name

def test_admin_update_bus(client, admin_token, sample_bus):
    """Admin can update bus -> 200 OK"""
    payload = {
        "price": 1200.0,
        "name": "Updated Test Express"
    }
    headers = {"Authorization": f"Bearer {admin_token}"}
    response = client.put(f"/buses/{sample_bus.id}", json=payload, headers=headers)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["price"] == 1200.0
    assert data["name"] == "Updated Test Express"

def test_admin_delete_bus_soft(client, admin_token, sample_bus):
    """Admin can soft delete bus -> 200 OK, sets is_active=False"""
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Perform soft delete
    response = client.delete(f"/buses/{sample_bus.id}", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["is_active"] is False

    # Verify bus no longer returns in active search listings
    list_response = client.get("/buses")
    assert len(list_response.json()["buses"]) == 0
