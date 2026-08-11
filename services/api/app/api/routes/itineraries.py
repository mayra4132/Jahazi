"""Itinerary generation routes."""
from fastapi import APIRouter

from app.ai.itinerary_generator import create_itinerary
from app.schemas.itinerary import ItineraryRequest, ItineraryResponse

router = APIRouter(prefix="/itineraries", tags=["Itineraries"])


@router.post("/generate", response_model=ItineraryResponse)
def generate_itinerary(request: ItineraryRequest) -> ItineraryResponse:
    return ItineraryResponse(**create_itinerary(**request.model_dump()))
