from datetime import UTC, datetime
from uuid import uuid4


def create_run_id(now: datetime | None = None) -> str:
    timestamp = now or datetime.now(UTC)
    return f"{timestamp:%Y%m%dT%H%M%SZ}-{uuid4().hex[:8]}"

