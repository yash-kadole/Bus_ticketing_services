import logging
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.search import NLSearchRequest, NLSearchResponse
from app.services import ai_search_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/search", tags=["AI Search"])

@router.post("/nl", response_model=NLSearchResponse)
def natural_language_search(
    request: NLSearchRequest,
    db: Session = Depends(get_db)
):
    """
    Executes an AI-powered natural language search.
    Parses user input, queries the database, scores matches, and sorts descending.
    """
    logger.info(f"Received NL search query: '{request.query}'")
    results, intent = ai_search_service.search_buses_nl(db, request.query)
    
    return NLSearchResponse(
        results=results,
        extracted_intent=intent
    )
