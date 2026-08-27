"""Provider selection without coupling consumers to a provider SDK."""

import os

from ai.exceptions import AIConfigurationError

from .base import AIProvider
from .fake import FakeAIProvider


def get_ai_provider(provider_name: str | None = None) -> AIProvider:
    selected = (provider_name or os.getenv("AI_PROVIDER", "fake")).strip().lower()
    if selected == "fake":
        return FakeAIProvider()
    raise AIConfigurationError(
        f"Unsupported AI provider: {selected}. Available providers: fake."
    )

