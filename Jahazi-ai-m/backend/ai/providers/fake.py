"""Deterministic provider required for local development and testing."""

from ai.contracts import AIRequest, AIResponse

from .base import AIProvider


class FakeAIProvider(AIProvider):
    PROVIDER_NAME = "fake"
    MODEL_NAME = "jahazi-fake-v1"

    async def generate(self, request: AIRequest) -> AIResponse:
        prompt = request.prompt.strip()
        if not prompt:
            return AIResponse(
                content="",
                provider=self.PROVIDER_NAME,
                model=self.MODEL_NAME,
                success=False,
                error_code="EMPTY_PROMPT",
                metadata={"mode": "deterministic"},
            )
        return AIResponse(
            content=(
                "JAHAZI fake-provider response. "
                "This response is for development and testing only."
            ),
            provider=self.PROVIDER_NAME,
            model=self.MODEL_NAME,
            metadata={
                "mode": "deterministic",
                "context_records_received": len(request.context),
            },
        )

