"""Provider interface for text-generation systems."""

from abc import ABC, abstractmethod

from ai.contracts import AIRequest, AIResponse


class AIProvider(ABC):
    @abstractmethod
    async def generate(self, request: AIRequest) -> AIResponse:
        raise NotImplementedError

