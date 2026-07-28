"""Main API router."""

from fastapi import APIRouter

from app.api.routes import attractions, auth, health
from app.config import settings


root_router = APIRouter()
versioned_router = APIRouter()
api_router = APIRouter()


root_router.include_router(health.router)
versioned_router.include_router(auth.router)
versioned_router.include_router(attractions.router)

api_router.include_router(root_router)
api_router.include_router(versioned_router, prefix=settings.api_prefix)
