"""Main API router."""

from fastapi import APIRouter

from app.api.routes import (
    admin,
    analytics,
    attractions,
    authentication,
    assistant,
    chat,
    events,
    favourites,
    health,
    interactions,
    itineraries,
    vendors,
)
from app.core.config import settings


root_router = APIRouter()
versioned_router = APIRouter()
api_router = APIRouter()


root_router.include_router(health.router)

versioned_router.include_router(authentication.router)
versioned_router.include_router(admin.router)
versioned_router.include_router(analytics.router)
versioned_router.include_router(attractions.router)
versioned_router.include_router(vendors.router)
versioned_router.include_router(events.router)
versioned_router.include_router(interactions.router)
versioned_router.include_router(assistant.router)
versioned_router.include_router(itineraries.router)
versioned_router.include_router(chat.router)
versioned_router.include_router(favourites.router)

api_router.include_router(root_router)
api_router.include_router(
    versioned_router,
    prefix=settings.api_prefix,
)
