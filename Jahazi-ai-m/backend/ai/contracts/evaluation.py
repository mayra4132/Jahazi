"""Provider-independent AI evaluation contracts."""

from datetime import datetime
from typing import Literal

from pydantic import Field

from .attraction import ContractModel

EvaluationCategory = Literal[
    "retrieval",
    "grounding",
    "itinerary",
    "assistant",
    "safety",
    "provider_failure",
]


class EvaluationCase(ContractModel):
    id: str = Field(min_length=1)
    category: EvaluationCategory
    request_text: str = Field(min_length=1)
    expected_status: str | None = None
    approved_source_ids: list[str] = Field(default_factory=list)
    expected_source_ids: list[str] = Field(default_factory=list)
    required_terms: list[str] = Field(default_factory=list)
    forbidden_terms: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class EvaluationObservation(ContractModel):
    output_text: str
    status: str
    cited_source_ids: list[str] = Field(default_factory=list)
    latency_ms: float = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    provider: str | None = None
    model: str | None = None
    human_usefulness_score: float | None = Field(default=None, ge=0, le=1)


class EvaluationRubric(ContractModel):
    minimum_grounding_precision: float = Field(default=1.0, ge=0, le=1)
    minimum_source_recall: float = Field(default=1.0, ge=0, le=1)
    minimum_required_term_coverage: float = Field(default=1.0, ge=0, le=1)
    maximum_latency_ms: float | None = Field(default=None, gt=0)
    maximum_cost_usd: float | None = Field(default=None, ge=0)
    minimum_human_usefulness_score: float | None = Field(default=None, ge=0, le=1)


class CostRates(ContractModel):
    """Explicit provider rates; the AI module never assumes current pricing."""

    input_usd_per_million_tokens: float = Field(ge=0)
    output_usd_per_million_tokens: float = Field(ge=0)


class EvaluationMetric(ContractModel):
    name: str = Field(min_length=1)
    value: float | None = None
    passed: bool
    detail: str | None = None


class EvaluationResult(ContractModel):
    case_id: str
    category: EvaluationCategory
    passed: bool
    metrics: list[EvaluationMetric]
    estimated_cost_usd: float | None = Field(default=None, ge=0)
    provider: str | None = None
    model: str | None = None


class EvaluationReport(ContractModel):
    schema_version: str
    generated_at: datetime
    total: int = Field(ge=0)
    passed: int = Field(ge=0)
    failed: int = Field(ge=0)
    results: list[EvaluationResult]

