from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
import os


@dataclass(frozen=True)
class AIRequest:
    """A request that can be sent to any JAHAZI AI provider."""

    prompt: str
    system_instruction: str | None = None
    context: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AIResponse:
    """A standard response returned by every JAHAZI AI provider."""

    content: str
    provider: str
    model: str
    success: bool = True
    error_code: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class AIProvider(ABC):
    """Interface that every AI provider must implement."""

    @abstractmethod
    async def generate(self, request: AIRequest) -> AIResponse:
        """Generate a response from an AI request."""
        raise NotImplementedError


class FakeAIProvider(AIProvider):
    """
    Predictable provider used during development and testing.

    It does not require Gemini, internet access, or an API key.
    """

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
            success=True,
            metadata={
                "mode": "deterministic",
                "context_records_received": len(request.context),
            },
        )

def get_ai_provider(
    provider_name: str | None = None,
) -> AIProvider:
    """
    Return the configured JAHAZI AI provider.

    Phase 0 supports the deterministic fake provider so that development
    and testing can continue without internet access or a paid API key.
    """

    selected_provider = (
        provider_name
        or os.getenv("AI_PROVIDER", "fake")
    ).strip().lower()

    if selected_provider == "fake":
        return FakeAIProvider()

    if selected_provider == "gemini":
        return GeminiAIProvider()

    raise ValueError(
        f"Unsupported AI provider: {selected_provider}. "
        "Supported providers are 'fake' and 'gemini'."
    )

class GeminiAIProvider(AIProvider):
    """Google Gemini provider used when AI_PROVIDER=gemini."""

    PROVIDER_NAME = "gemini"

    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key or api_key == "YOUR_GEMINI_API_KEY":
            raise ValueError("GEMINI_API_KEY is required when AI_PROVIDER=gemini.")
        from google import genai
        self._client = genai.Client(api_key=api_key)
        self._model = os.getenv(
            "GEMINI_MODEL", "gemini-3.1-flash-lite-preview"
        ).strip()

    async def generate(self, request: AIRequest) -> AIResponse:
        context_text = "\n\n".join(
            "\n".join(f"{key}: {value}" for key, value in item.items())
            for item in request.context
        )
        prompt = request.prompt.strip()
        if context_text:
            prompt = f"USER QUESTION:\n{prompt}\n\nVERIFIED CONTEXT:\n{context_text}"

        try:
            from google.genai import types

            response = self._client.models.generate_content(
                model=self._model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=request.system_instruction,
                    temperature=0.2,
                ),
            )
            content = (response.text or "").strip()
            return AIResponse(
                content=content,
                provider=self.PROVIDER_NAME,
                model=self._model,
                success=bool(content),
                error_code=None if content else "EMPTY_RESPONSE",
            )
        except Exception as exc:
            return AIResponse(
                content="",
                provider=self.PROVIDER_NAME,
                model=self._model,
                success=False,
                error_code="PROVIDER_ERROR",
                metadata={"error": str(exc)},
            )
