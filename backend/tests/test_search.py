import pytest
from datetime import datetime, timedelta
from fastapi import status
from app.services import ai_search_service
from app.models.bus import Bus

def test_nl_search_with_mock_llm(client, db, monkeypatch, sample_bus):
    """
    Mock the LLM API call to return a specific travel intent.
    Verify database filtering, score calculations, and sorting.
    """
    # 1. Create a set of buses with different attributes to test scoring
    # sample_bus: AC, Hyderabad -> Bangalore, morning, price 1000
    
    # Bus 2: AC, Hyderabad -> Bangalore, morning, price 1500 (Matches route, type, and time)
    bus2 = Bus(
        name="Deccan Cruiser",
        origin="Hyderabad",
        destination="Bangalore",
        departure_time=datetime(2026, 6, 19, 10, 0),  # Fixed Morning: 10:00 AM
        bus_type="AC",
        total_seats=30,
        available_seats=15,
        price=1500.0,
        is_active=True
    )
    # Bus 3: AC, Mumbai -> Pune, morning, price 450 (Matches type/time, but wrong route - should be filtered out)
    bus3 = Bus(
        name="Mumbai Express",
        origin="Mumbai",
        destination="Pune",
        departure_time=datetime(2026, 6, 19, 8, 0),  # Morning
        bus_type="AC",
        total_seats=40,
        available_seats=20,
        price=450.0,
        is_active=True
    )
    db.add(bus2)
    db.add(bus3)
    db.commit()

    # 2. Mock LLM intent extraction
    def mock_extract_intent(query: str):
        return {
            "origin": "Hyderabad",
            "destination": "Bangalore",
            "date": None,
            "time_preference": "morning",
            "bus_type": "AC",
            "max_price": None
        }
    
    monkeypatch.setattr(ai_search_service, "extract_intent_with_llm", mock_extract_intent)

    # 3. Execute NL Search API request
    payload = {"query": "Find AC morning buses from Hyderabad to Bangalore"}
    response = client.post("/search/nl", json=payload)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "results" in data
    assert "extracted_intent" in data
    
    results = data["results"]
    intent = data["extracted_intent"]
    
    # Assert filters worked: Only buses from Hyderabad -> Bangalore are returned
    # bus3 (Mumbai -> Pune) should be filtered out.
    assert len(results) == 2
    
    # Verify scores:
    # both match AC (+25) and Morning (+20) + base (+10) + seat availability (+1) = 56
    assert results[0]["match_score"] == 56
    assert results[1]["match_score"] == 56

def test_search_fallback_keyword_parser():
    """Verify that the fallback regex/keyword parser correctly extracts entities"""
    query = "Find AC Sleeper from Hyderabad to Bangalore tomorrow morning under 1200"
    intent = ai_search_service.parse_intent_fallback(query)
    
    assert intent["origin"] == "Hyderabad"
    assert intent["destination"] == "Bangalore"
    assert intent["bus_type"] == "Sleeper" or intent["bus_type"] == "AC"  # regex matches first found
    assert intent["time_preference"] == "morning"
    assert intent["max_price"] == 1200.0
    
    # Check date is tomorrow's date string
    tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    assert intent["date"] == tomorrow_str

def test_nl_search_api_llm_failure_trigger_fallback(client, db, monkeypatch, sample_bus):
    """
    Test that when the LLM service raises an exception, the search pipeline
    gracefully calls the fallback keyword parser and still returns valid results.
    """
    # Force LLM function to raise exception
    def mock_llm_crash(query: str):
        raise Exception("API network connection timed out")
        
    monkeypatch.setattr(ai_search_service, "extract_intent_with_llm", mock_llm_crash)
    
    # Perform search using terms that the fallback parser can extract
    payload = {"query": "buses from Hyderabad to Bangalore AC"}
    response = client.post("/search/nl", json=payload)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data["results"]) == 1
    assert data["results"][0]["id"] == sample_bus.id
    # Fallback intent should be filled
    assert data["extracted_intent"]["origin"] == "Hyderabad"
    assert data["extracted_intent"]["destination"] == "Bangalore"
    assert data["extracted_intent"]["bus_type"] == "AC"
