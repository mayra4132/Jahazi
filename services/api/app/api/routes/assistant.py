"""JAHAZI AI assistant routes."""
from fastapi import APIRouter

from app.ai.assistant_service import answer_question
from app.api.dependencies import DatabaseSession
from app.schemas.assistant import AssistantRequest, AssistantResponse

router = APIRouter(prefix="/assistant", tags=["Assistant"])


@router.post("/chat", response_model=AssistantResponse)
async def chat(request: AssistantRequest, db: DatabaseSession) -> AssistantResponse:
    return AssistantResponse(**await answer_question(db, request.question, request.limit))
