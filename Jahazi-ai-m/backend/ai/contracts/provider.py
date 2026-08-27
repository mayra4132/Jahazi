"""Provider-neutral request and response contracts."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AIRequest:
    prompt: str
    system_instruction: str | None = None
    context: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AIResponse:
    content: str
    provider: str
    model: str
    success: bool = True
    error_code: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

