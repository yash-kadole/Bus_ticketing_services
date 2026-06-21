from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.schemas.bus import BusOut

class BusSearchOut(BusOut):
    match_score: int

class NLSearchRequest(BaseModel):
    query: str

class NLSearchResponse(BaseModel):
    results: List[BusSearchOut]
    extracted_intent: Dict[str, Any]
