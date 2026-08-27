"""Conversation-history port implemented by the backend integration owner."""

from typing import Protocol

from ai.contracts import ConversationMessage


class ConversationSource(Protocol):
    async def get_recent_messages(
        self, conversation_id: str, limit: int
    ) -> list[ConversationMessage]: ...

