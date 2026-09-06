"""JAHAZI AI assistant routes."""

from fastapi import APIRouter, HTTPException, status

from app.ai.assistant_service import answer_question
from app.api.dependencies import CurrentUser, DatabaseSession
from app.repositories.chat_repository import ChatRepository
from app.schemas.assistant import (
    AssistantRequest,
    AssistantResponse,
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionDetailResponse,
    ChatSessionResponse,
)

router = APIRouter(prefix="/assistant", tags=["Assistant"])


@router.post("/chat", response_model=AssistantResponse)
async def chat(
    request: AssistantRequest,
    db: DatabaseSession,
) -> AssistantResponse:
    """Answer a standalone assistant question."""

    return AssistantResponse(
        **await answer_question(
            db,
            request.question,
            request.limit,
        )
    )


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    request: ChatSessionCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ChatSessionResponse:
    """Create a chat session for the authenticated user."""

    repository = ChatRepository(db)

    session = repository.create_session(
        user_id=current_user.id,
        title=request.title,
    )

    db.commit()

    return ChatSessionResponse.model_validate(
        session,
        from_attributes=True,
    )


@router.get(
    "/sessions",
    response_model=list[ChatSessionResponse],
)
def list_sessions(
    db: DatabaseSession,
    current_user: CurrentUser,
) -> list[ChatSessionResponse]:
    """List chat sessions belonging to the authenticated user."""

    repository = ChatRepository(db)

    sessions = repository.list_sessions(
        user_id=current_user.id,
    )

    return [
        ChatSessionResponse.model_validate(
            session,
            from_attributes=True,
        )
        for session in sessions
    ]


@router.get(
    "/sessions/{session_id}",
    response_model=ChatSessionDetailResponse,
)
def get_session(
    session_id: str,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ChatSessionDetailResponse:
    """Return one chat session and its conversation history."""

    repository = ChatRepository(db)

    session = repository.get_session(
        session_id=session_id,
        user_id=current_user.id,
    )

    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Chat session not found.",
        )

    messages = repository.list_messages(
        session_id=session.id,
    )

    response = ChatSessionDetailResponse.model_validate(
        session,
        from_attributes=True,
    )

    response.messages = [
        ChatMessageResponse.model_validate(
            message,
            from_attributes=True,
        )
        for message in messages
    ]

    return response


@router.post(
    "/sessions/{session_id}/messages",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    session_id: str,
    request: ChatMessageCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ChatMessageResponse:
    """Persist a user message and the assistant response."""

    repository = ChatRepository(db)

    session = repository.get_session(
        session_id=session_id,
        user_id=current_user.id,
    )

    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Chat session not found.",
        )

    # Persist the user's message first.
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
            provider=result.get("provider"),
            model=result.get("model"),
            success=result.get("success", True),
            error_code=result.get("error_code"),
        )

        db.commit()

        return ChatMessageResponse.model_validate(
            assistant_message,
            from_attributes=True,
        )

    except Exception:
        db.rollback()

        # Return a safe persisted failure instead of exposing
        # provider/database internals to the client.
        session = repository.get_session(
            session_id=session_id,
            user_id=current_user.id,
        )

        if session is None:
            raise HTTPException(
                status_code=404,
                detail="Chat session not found.",
            )

        error_message = repository.add_message(
            session_id=session.id,
            role="assistant",
            content="Sorry, I couldn't process your request right now.",
            success=False,
            error_code="assistant_unavailable",
        )

        db.commit()

        return ChatMessageResponse.model_validate(
            error_message,
            from_attributes=True,
        )