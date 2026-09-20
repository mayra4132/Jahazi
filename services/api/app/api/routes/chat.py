"""Authenticated chat session and message API routes."""

from fastapi import APIRouter, HTTPException, status

from app.ai.assistant_service import answer_question
from app.api.dependencies import CurrentUser, DatabaseSession
from app.repositories.chat_repository import ChatRepository
from app.repositories.interaction_repository import InteractionRepository
from app.schemas.assistant import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionDetailResponse,
    ChatSessionResponse,
)
from app.schemas.interactions import InteractionEventCreate
from app.services.interaction_service import InteractionService


router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_chat_session(
    request: ChatSessionCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ChatSessionResponse:
    repository = ChatRepository(db)

    session = repository.create_session(
        user_id=current_user.id,
        title=request.title,
    )

    db.commit()
    db.refresh(session)

    return ChatSessionResponse.model_validate(session)


@router.get(
    "/sessions",
    response_model=list[ChatSessionResponse],
)
def list_chat_sessions(
    db: DatabaseSession,
    current_user: CurrentUser,
) -> list[ChatSessionResponse]:
    repository = ChatRepository(db)

    sessions = repository.list_sessions(
        user_id=current_user.id,
    )

    return [
        ChatSessionResponse.model_validate(session)
        for session in sessions
    ]


@router.get(
    "/sessions/{session_id}",
    response_model=ChatSessionDetailResponse,
)
def get_chat_session(
    session_id: str,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ChatSessionDetailResponse:
    repository = ChatRepository(db)

    session = repository.get_session(
        session_id=session_id,
        user_id=current_user.id,
    )

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found.",
        )

    messages = repository.list_messages(session.id)

    return ChatSessionDetailResponse(
        id=session.id,
        user_id=session.user_id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        messages=[
            ChatMessageResponse.model_validate(message)
            for message in messages
        ],
    )


@router.post(
    "/sessions/{session_id}/messages",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_chat_message(
    session_id: str,
    request: ChatMessageCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ChatMessageResponse:
    repository = ChatRepository(db)

    session = repository.get_session(
        session_id=session_id,
        user_id=current_user.id,
    )

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found.",
        )

    repository.add_message(
        session_id=session.id,
        role="user",
        content=request.content,
    )

    try:
        result = await answer_question(
            db,
            request.content,
            request.limit,
        )

        assistant_message = repository.add_message(
            session_id=session.id,
            role="assistant",
            content=result["answer"],
            provider=result["provider"],
            model=result["model"],
            success=result["success"],
            error_code=result["error_code"],
        )

        InteractionService(
            InteractionRepository(db)
        ).record(
            InteractionEventCreate(
                event_type="chat",
                entity_type="chat_session",
                entity_id=session.id,
                metadata={"success": result["success"]},
            ),
            user_id=current_user.id,
        )

        db.commit()
        db.refresh(assistant_message)

        return ChatMessageResponse.model_validate(
            assistant_message
        )

    except Exception:
        repository.add_message(
            session_id=session.id,
            role="assistant",
            content=(
                "Sorry, I couldn't process your request right now."
            ),
            success=False,
            error_code="assistant_unavailable",
        )

        db.commit()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is temporarily unavailable.",
        )