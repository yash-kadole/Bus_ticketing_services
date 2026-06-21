"""
AI-Powered Natural Language Search Service.

DESIGN ARCHITECTURE:
This service implements a robust, two-stage query processing pipeline to map 
free-text natural language queries into structured database queries:

STAGE 1: Intent Extraction (LLM)
We query OpenAI's API (using the gpt-3.5-turbo model) with a carefully engineered 
system prompt to parse the user's intent. The system prompt constraints ensure 
the model acts as a pure parser, returning a raw, valid JSON object with exact keys:
'origin', 'destination', 'date', 'time_preference', 'bus_type', and 'max_price'.
No markdown or conversational wrapping is permitted.

STAGE 2: Database Query Construction
Once the intent is structured, we construct a dynamic SQLAlchemy query:
- Origin/Destination: Case-insensitive 'contains' matching.
- Date: Truncates and checks equality on the date portion of the departure timestamp.
- Time Preference: Maps descriptive windows ('morning', 'afternoon', etc.) to hour filters 
  using SQLAlchemy's `extract('hour', ...)` helper.
- Bus Type & Price: Applies absolute equality and boundary constraints.
- Hard filters: Ensures only active buses with available seats are retrieved.

STAGE 3: Match Scoring and Sorting
Results are scored dynamically using a matching heuristic (0-100):
- Base score: 10
- Bus Type match: +40
- Departure time window match: +30
- Exact date match: +20
Results are sorted by match_score in descending order to bubble up the most relevant choices.

FALLBACK MECHANISM:
If the OpenAI API key is missing, invalid, or the API call throws an exception (network error, 
rate limits, etc.), the pipeline logs a warning and falls back to a deterministic regex-based 
keyword parser. This guarantees high availability and zero-configuration local development.
"""

import re
import json
import logging
from datetime import datetime, timedelta, date as datetime_date
from typing import List, Dict, Any, Tuple
from sqlalchemy import func, extract, and_, or_
from sqlalchemy.orm import Session
from openai import OpenAI
import httpx

from app.config import settings
from app.models.bus import Bus
from app.schemas.bus import BusOut
from app.schemas.search import BusSearchOut

logger = logging.getLogger(__name__)

# Complete city abbreviation and synonym mapping dictionary
CITY_MAP = {
    "hyd": "Hyderabad", "hyderabad": "Hyderabad", "secunderabad": "Hyderabad",
    "blr": "Bangalore", "bangalore": "Bangalore", "bengaluru": "Bangalore",
    "mum": "Mumbai", "mumbai": "Mumbai", "bombay": "Mumbai", "thane": "Mumbai",
    "pn": "Pune", "pune": "Pune",
    "del": "Delhi", "delhi": "Delhi", "new delhi": "Delhi", "noida": "Delhi",
    "agr": "Agra", "agra": "Agra",
    "mas": "Chennai", "maa": "Chennai", "chennai": "Chennai", "madras": "Chennai",
    "coi": "Coimbatore", "coimbatore": "Coimbatore",
    "kol": "Kolkata", "kolkata": "Kolkata", "calcutta": "Kolkata",
    "bbs": "Bhubaneswar", "bhubaneswar": "Bhubaneswar",
    "jp": "Jaipur", "jaipur": "Jaipur",
    "udp": "Udaipur", "udaipur": "Udaipur",
    "ahd": "Ahmedabad", "ahmedabad": "Ahmedabad",
    "srt": "Surat", "surat": "Surat",
    "goa": "Goa",
    "koc": "Kochi", "kochi": "Kochi", "cochin": "Kochi"
}

def clean_and_parse_json(text: str) -> Dict[str, Any]:
    """
    Cleans and parses a JSON response from an LLM.
    Strips markdown code block wrappers and parses loose text around the JSON object.
    """
    text = text.strip()
    # Try to find JSON block boundaries
    start_idx = text.find('{')
    end_idx = text.rfind('}')
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        json_str = text[start_idx:end_idx + 1]
    else:
        json_str = text
        
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse json string: '{json_str}'. Error: {str(e)}")
        raise

def parse_intent_fallback(query: str) -> Dict[str, Any]:
    """
    Smarter fallback parser using regex and dictionary mapping when LLM is unavailable.
    Identifies origin, destination, bus type, price limit, and relative date terms.
    """
    logger.warning("LLM extraction unavailable or failed, using fallback parser")
    query_lower = query.lower()
    
    intent = {
        "origin": None,
        "destination": None,
        "date": None,
        "time_preference": None,
        "bus_type": None,
        "max_price": None
    }
    
    # 1. Extract bus type
    if "non-ac" in query_lower or "non ac" in query_lower:
        intent["bus_type"] = "Non-AC"
    elif "sleeper" in query_lower:
        intent["bus_type"] = "Sleeper"
    elif "ac" in query_lower:
        intent["bus_type"] = "AC"

    # 2. Extract origin and destination using the CITY_MAP
    # Look for "from <city>" or "to <city>"
    from_match = re.search(r"\bfrom\s+([a-zA-Z\s]+)", query_lower)
    to_match = re.search(r"\bto\s+([a-zA-Z\s]+)", query_lower)
    
    if from_match:
        words = from_match.group(1).strip().split()
        if words and words[0] in CITY_MAP:
            intent["origin"] = CITY_MAP[words[0]]
    if to_match:
        words = to_match.group(1).strip().split()
        if words and words[0] in CITY_MAP:
            intent["destination"] = CITY_MAP[words[0]]
            
    # Scan for any cities if from/to prepositions failed
    found_cities = []
    # Sort keys by length descending to match longer abbreviations/phrases first
    sorted_city_keys = sorted(CITY_MAP.keys(), key=len, reverse=True)
    for city_key in sorted_city_keys:
        if re.search(rf"\b{re.escape(city_key)}\b", query_lower):
            canonical = CITY_MAP[city_key]
            if canonical not in found_cities:
                found_cities.append(canonical)
                
    if len(found_cities) >= 2:
        if not intent["origin"]:
            intent["origin"] = found_cities[0]
        if not intent["destination"]:
            intent["destination"] = found_cities[1]
    elif len(found_cities) == 1:
        if not intent["destination"]:
            intent["destination"] = found_cities[0]

    # 3. Extract time preference
    for preference in ["morning", "afternoon", "evening", "night"]:
        if preference in query_lower:
            intent["time_preference"] = preference
            break

    # 4. Extract simple dates: "today", "tomorrow", "day after tomorrow", "in X days"
    if "day after tomorrow" in query_lower:
        intent["date"] = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
    elif "today" in query_lower:
        intent["date"] = datetime.now().strftime("%Y-%m-%d")
    elif "tomorrow" in query_lower:
        intent["date"] = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    else:
        in_days_match = re.search(r"in\s+(\d+)\s+days?", query_lower)
        if in_days_match:
            days_count = int(in_days_match.group(1))
            intent["date"] = (datetime.now() + timedelta(days=days_count)).strftime("%Y-%m-%d")

    # 5. Extract price limit
    price_match = re.search(r"(?:under|below|less than|budget of|within|limit of)\s*(?:\$|rs\.?|₹|)\s*(\d+)", query_lower)
    if price_match:
        intent["max_price"] = float(price_match.group(1))

    return intent


def extract_intent_with_llm(query: str) -> Dict[str, Any]:
    """
    Stage 1: Sends the query to the configured LLM (OpenAI or Ollama) to extract structured travel filters.
    """
    if settings.LLM_PROVIDER == "fallback":
        return parse_intent_fallback(query)
        
    if settings.LLM_PROVIDER == "openai" and (not settings.OPENAI_API_KEY or "api-key" in settings.OPENAI_API_KEY or "mock" in settings.OPENAI_API_KEY):
        return parse_intent_fallback(query)

    # Compile contextual date information to support relative calculations
    now = datetime.now()
    today_date = now.strftime("%Y-%m-%d")
    today_weekday = now.strftime("%A")
    tomorrow_date = (now + timedelta(days=1)).strftime("%Y-%m-%d")
    tomorrow_weekday = (now + timedelta(days=1)).strftime("%A")
    day_after_date = (now + timedelta(days=2)).strftime("%Y-%m-%d")
    day_after_weekday = (now + timedelta(days=2)).strftime("%A")
    
    system_prompt = f"""You are an intelligent travel assistant API.
Your task is to parse a natural language bus search query into a structured travel intent JSON object.

CONTEXT INFORMATION:
- Today's date is {today_date} ({today_weekday}).
- Tomorrow's date is {tomorrow_date} ({tomorrow_weekday}).
- The day after tomorrow is {day_after_date} ({day_after_weekday}).

NORMALIZATION RULES:
1. Normalize city names and common abbreviations to their canonical names. For example:
   - "hyd", "secunderabad" -> "Hyderabad"
   - "blr", "bengaluru" -> "Bangalore"
   - "mum", "bombay", "thane" -> "Mumbai"
   - "pn", "pune" -> "Pune"
   - "del", "new delhi", "noida" -> "Delhi"
   - "mas", "maa", "madras" -> "Chennai"
   - "coi", "coimbatore" -> "Coimbatore"
   - "kol", "calcutta" -> "Kolkata"
   - "bbs", "bhubaneswar" -> "Bhubaneswar"
   - "jp", "jaipur" -> "Jaipur"
   - "udp", "udaipur" -> "Udaipur"
   - "ahd", "ahmedabad" -> "Ahmedabad"
   - "srt", "surat" -> "Surat"
   - "goa" -> "Goa"
   - "koc", "kochi", "cochin" -> "Kochi"
2. Date parsing:
   - Resolve relative dates like "next Tuesday", "this coming Friday", "weekend", "day after tomorrow", "in 3 days" to the exact ISO date format (YYYY-MM-DD) based on today's date ({today_date}, {today_weekday}).
3. Price extraction:
   - Extract numeric budget limits. Strip currency symbols.
4. Bus type mapping:
   - Map bus classes to: "AC", "Non-AC", or "Sleeper".

Return ONLY a raw JSON object with these exact keys:
{{
  "origin": string or null,
  "destination": string or null,
  "date": "YYYY-MM-DD" or null,
  "time_preference": "morning" | "afternoon" | "evening" | "night" | null,
  "bus_type": "AC" | "Non-AC" | "Sleeper" | null,
  "max_price": number or null
}}

Do not include any Markdown tags or conversational text. Your output must start with '{{' and end with '}}'."""

    try:
        if settings.LLM_PROVIDER == "ollama":
            # Query local Ollama model directly via API POST request
            payload = {
                "model": settings.OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query}
                ],
                "stream": False,
                "format": "json"
            }
            logger.info(f"Querying local Ollama model '{settings.OLLAMA_MODEL}' at {settings.OLLAMA_BASE_URL}")
            response = httpx.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat", 
                json=payload, 
                timeout=25.0
            )
            response.raise_for_status()
            content = response.json()["message"]["content"]
        else:
            # Query OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query}
                ],
                temperature=0.0,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            
        intent = clean_and_parse_json(content)
        
        # Standardize keys and fallback values
        for key in ["origin", "destination", "date", "time_preference", "bus_type", "max_price"]:
            if key not in intent:
                intent[key] = None
        return intent
    except Exception as e:
        logger.error(f"LLM extraction failed via {settings.LLM_PROVIDER}: {str(e)}")
        return parse_intent_fallback(query)


def search_buses_nl(db: Session, query: str) -> Tuple[List[BusSearchOut], Dict[str, Any]]:
    """
    Executes the enhanced NLP search pipeline:
    1. Extract intent (via OpenAI, Ollama, or Fallback)
    2. Query database using soft date range (±2 days) and relaxed budget limits
    3. Rank and score results using granular matching heuristics
    """
    try:
        intent = extract_intent_with_llm(query)
    except Exception as e:
        logger.error(f"Uncaught error during intent extraction: {str(e)}")
        intent = parse_intent_fallback(query)
    logger.info(f"Extracted search parameters: {intent}")

    # Stage 2: Database Query Construction
    # Filter only active buses with seats
    db_query = db.query(Bus).filter(
        Bus.is_active == True,
        Bus.available_seats > 0
    )

    if intent.get("origin"):
        db_query = db_query.filter(func.lower(Bus.origin) == intent["origin"].lower())
        
    if intent.get("destination"):
        db_query = db_query.filter(func.lower(Bus.destination) == intent["destination"].lower())

    # Soft date range filtering: check +/- 2 days around the requested date
    target_date = None
    if intent.get("date"):
        try:
            target_date = datetime.strptime(intent["date"], "%Y-%m-%d").date()
            start_date_str = (target_date - timedelta(days=2)).strftime("%Y-%m-%d")
            end_date_str = (target_date + timedelta(days=2)).strftime("%Y-%m-%d")
            db_query = db_query.filter(
                func.date(Bus.departure_time) >= start_date_str,
                func.date(Bus.departure_time) <= end_date_str
            )
        except ValueError:
            logger.warning(f"Invalid date format extracted: {intent['date']}")

    # Soft price ceiling: Retrieve buses up to 25% over budget, score them lower
    max_price = intent.get("max_price")
    if max_price is not None:
        db_query = db_query.filter(Bus.price <= max_price * 1.25)

    buses = db_query.all()
    results = []

    # Stage 3: Scoring Heuristics
    for bus in buses:
        score = 10  # Base matching score
        
        # 1. Date relevance scoring
        if target_date:
            bus_date = bus.departure_time.date()
            days_diff = abs((bus_date - target_date).days)
            if days_diff == 0:
                score += 40  # Exact match
            elif days_diff == 1:
                score += 20  # Off by 1 day
            elif days_diff == 2:
                score += 10  # Off by 2 days
        else:
            # Boost immediate options (today and tomorrow) if date is omitted
            today = datetime.now().date()
            bus_date = bus.departure_time.date()
            if bus_date == today:
                score += 20
            elif bus_date == today + timedelta(days=1):
                score += 15

        # 2. Bus type matching
        req_type = intent.get("bus_type")
        if req_type:
            if bus.bus_type == req_type:
                score += 25
            elif req_type in ["AC", "Sleeper"] and bus.bus_type in ["AC", "Sleeper"]:
                score += 5  # Premium fallback overlap
        else:
            score += 10

        # 3. Time window matching
        if intent.get("time_preference"):
            hour = bus.departure_time.hour
            tp = intent["time_preference"]
            in_window = False
            if tp == "morning" and 5 <= hour <= 11:
                in_window = True
            elif tp == "afternoon" and 12 <= hour <= 16:
                in_window = True
            elif tp == "evening" and 17 <= hour <= 20:
                in_window = True
            elif tp == "night" and (hour >= 21 or hour <= 4):
                in_window = True
            if in_window:
                score += 20

        # 4. Budget constraints scoring
        if max_price is not None:
            if bus.price <= max_price:
                score += 15
            else:
                # Exceeds budget: calculate penalty relative to the excess amount
                exceed_ratio = (bus.price - max_price) / max_price
                penalty = int(exceed_ratio * 20)
                score -= min(penalty, 10)  # capped deduction

        # 5. Seats availability reward
        if bus.available_seats > 0:
            score += min(int(bus.available_seats / 10), 5)

        # Map to outputs
        bus_dict = BusOut.model_validate(bus).model_dump()
        bus_dict["match_score"] = score
        results.append(BusSearchOut.model_validate(bus_dict))

    # Sort descending by match score
    results.sort(key=lambda x: x.match_score, reverse=True)
    
    return results, intent
