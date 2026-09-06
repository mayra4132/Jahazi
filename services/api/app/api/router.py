"""Main API router."""

from fastapi import APIRouter

from app.api.routes import (
    admin,
    analytics,
    assistant,
    attractions,
    authentication,
    chat,
    events,
    health,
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
versioned_router.include_router(assistant.router)
versioned_router.include_router(itineraries.router)
versioned_router.include_router(chat.router)


api_router.include_router(root_router)
api_router.include_router(
    versioned_router,
    prefix=settings.api_prefix,
)
