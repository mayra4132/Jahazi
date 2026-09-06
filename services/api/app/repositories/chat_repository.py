"""Database operations for JAHAZI chat sessions and messages."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ChatMessage, ChatSession


class ChatRepository:
    """Database queries for chat sessions and conversation history."""

    def __init__(self, db: Session):
        self.db = db

    def create_session(
        self,
        user_id: str,
        title: str | None = None,
    ) -> ChatSession:
        """Create a new chat session for a user."""

        session = ChatSession(
            user_id=user_id,
            title=title,
        )
        self.db.add(session)
        self.db.flush()
        return session

    def get_session(
        self,
        session_id: str,
        user_id: str,
    ) -> ChatSession | None:
        """Return a session only when it belongs to the given user."""

        statement = select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
        )
        return self.db.scalar(statement)

    def list_sessions(
        self,
        user_id: str,
    ) -> list[ChatSession]:
        """Return the user's chat sessions, newest first."""

        statement = (
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(
                ChatSession.updated_at.desc(),
                ChatSession.id.desc(),
            )
        )
        return list(self.db.scalars(statement))

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        *,
        provider: str | None = None,
        model: str | None = None,
        success: bool = True,
        error_code: str | None = None,
    ) -> ChatMessage:
        """Persist one message in a chat session."""

        message = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            provider=provider,
            model=model,
            success=success,
            error_code=error_code,
        )
        self.db.add(message)
        self.db.flush()
        return message

    def list_messages(
        self,
        session_id: str,
    ) -> list[ChatMessage]:
        """Return messages in chronological order."""

        statement = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(
                ChatMessage.created_at.asc(),
                ChatMessage.id.asc(),
            )
        )
        return list(self.db.scalars(statement))