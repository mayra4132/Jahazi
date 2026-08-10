from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.backend_developer.auth_routes import router as auth_router

from backend.services.place_service import (
    get_place_by_id,
    load_places,
    recommend_places,
    search_places,
)

from backend.services.itinerary_service import create_itinerary

class RecommendationRequest(BaseModel):
    interests: list[str] = Field(
        default_factory=list,
        examples=[["beach", "sunset"]],
    )

    budget_level: str | None = Field(
        default=None,
        examples=["low"],
    )

    location: str | None = Field(
        default=None,
        examples=["Stone Town"],
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=10,
    )

class KnowledgeSearchRequest(BaseModel):
    question: str = Field(
        min_length=2,
        examples=[
            "Where can I learn about Zanzibar history?"
        ],
    )

    limit: int = Field(
        default=3,
        ge=1,
        le=5,
    )

class ChatRequest(BaseModel):
    question: str = Field(
        min_length=2,
        max_length=500,
        examples=[
            "Which places are suitable for someone interested in history?"
        ],
    )

class ItineraryRequest(BaseModel):
    days: int = Field(
        default=1,
        ge=1,
        le=7,
    )

    total_budget_tzs: int = Field(
        ge=0,
        examples=[100000],
    )

    interests: list[str] = Field(
        default_factory=list,
        examples=[["history", "food"]],
    )

    budget_level: str | None = Field(
        default=None,
        examples=["low"],
    )

    location: str | None = Field(
        default=None,
        examples=["Stone Town"],
    )

app = FastAPI(
    title="Jahazi Zanzibar AI",
    description="AI-powered Zanzibar tourism assistant",
    version="0.1.0",
)

app.include_router(auth_router)

# This allows our frontend to communicate with the backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict[str, str]:
    """Basic route used to confirm that the API is running."""
    return {
        "message": "Jahazi Zanzibar AI backend is running",
        "status": "success",
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    """Health endpoint used by the frontend and during testing."""
    return {
        "status": "healthy",
        "service": "jahazi-ai-backend",
        "time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/places")
def list_places() -> dict[str, Any]:
    """Return all places in the local Zanzibar tourism dataset."""

    places = load_places()

    return {
        "count": len(places),
        "places": places,
    }


@app.get("/places/search")
def search_tourism_places(query: str) -> dict[str, Any]:
    """Search Zanzibar tourism places using a keyword."""

    results = search_places(query)

    return {
        "query": query,
        "count": len(results),
        "places": results,
    }


@app.get("/places/{place_id}")
def read_place(place_id: int) -> dict[str, Any]:
    """Return one tourism place using its ID."""

    place = get_place_by_id(place_id)

    if place is None:
        return {
            "status": "not_found",
            "message": f"No place was found with ID {place_id}.",
        }

    return {
        "status": "success",
        "place": place,
    }


@app.post("/recommendations")
def create_recommendations(
    request: RecommendationRequest,
) -> dict[str, Any]:
    """Recommend Zanzibar places based on tourist preferences."""

    recommendations = recommend_places(
        interests=request.interests,
        budget_level=request.budget_level,
        location=request.location,
        limit=request.limit,
    )

    return {
        "preferences": request.model_dump(),
        "count": len(recommendations),
        "recommendations": recommendations,
    }

@app.post("/knowledge/search")
def search_tourism_knowledge(
    request: KnowledgeSearchRequest,
) -> dict[str, Any]:
    """
    Search long-form Zanzibar tourism documents using ChromaDB.
    """
    from backend.services.rag_service import search_knowledge_base

    matches = search_knowledge_base(
        query=request.question,
        limit=request.limit,
    )

    return {
        "question": request.question,
        "count": len(matches),
        "matches": matches,
    }

@app.post("/chat")
def chat_with_jahazi(
    request: ChatRequest,
) -> dict[str, Any]:
    """
    Answer a tourist's question using retrieved Zanzibar information.
    """
    from backend.services.chat_service import create_chat_response

    return create_chat_response(
        question=request.question,
    )

@app.post("/itinerary")
def generate_itinerary(
    request: ItineraryRequest,
) -> dict[str, Any]:
    """
    Generate a simple budget-aware Zanzibar itinerary.
    """

    return create_itinerary(
        days=request.days,
        total_budget_tzs=request.total_budget_tzs,
        interests=request.interests,
        budget_level=request.budget_level,
        location=request.location,
    )
