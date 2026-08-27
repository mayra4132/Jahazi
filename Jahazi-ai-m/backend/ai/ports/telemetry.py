"""Safe telemetry boundary implemented by the operations integration owner."""

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class TelemetryEvent:
    name: str
    duration_ms: float | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


class AITelemetry(Protocol):
    """Record metadata only; implementations must not log secrets or prompts."""

    def record(self, event: TelemetryEvent) -> None: ...

