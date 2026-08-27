"""Public data contracts owned by the JAHAZI AI module."""

from .assistant import AssistantRequest, AssistantResponse, ConversationMessage
from .attraction import AIAttraction, KnowledgeRecord, SourceReference
from .evaluation import (
    CostRates,
    EvaluationCase,
    EvaluationMetric,
    EvaluationObservation,
    EvaluationReport,
    EvaluationResult,
    EvaluationRubric,
)
from .itinerary import (
    ItineraryDay,
    ItineraryItem,
    ItineraryRequest,
    ItineraryResponse,
)
from .provider import AIRequest, AIResponse
from .retrieval import (
    EmbeddingRecord,
    IndexingReport,
    RetrievalFilters,
    RetrievalQuery,
    RetrievalResult,
)

__all__ = [
    "AIAttraction",
    "AIRequest",
    "AIResponse",
    "AssistantRequest",
    "AssistantResponse",
    "ConversationMessage",
    "CostRates",
    "EmbeddingRecord",
    "EvaluationCase",
    "EvaluationMetric",
    "EvaluationObservation",
    "EvaluationReport",
    "EvaluationResult",
    "EvaluationRubric",
    "IndexingReport",
    "ItineraryDay",
    "ItineraryItem",
    "ItineraryRequest",
    "ItineraryResponse",
    "KnowledgeRecord",
    "RetrievalFilters",
    "RetrievalQuery",
    "RetrievalResult",
    "SourceReference",
]

