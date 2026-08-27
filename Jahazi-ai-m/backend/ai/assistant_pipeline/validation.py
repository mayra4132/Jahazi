"""Parse and ground travel-assistant provider output."""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import ValidationError

from ai.contracts import AIAttraction, AssistantResponse, KnowledgeRecord
from ai.exceptions import AIValidationError


def parse_assistant_response(content: str) -> AssistantResponse:
    if not content.strip():
        raise AIValidationError("Provider returned an empty assistant response.")
    try:
        return AssistantResponse.model_validate_json(content)
    except ValidationError as error:
        raise AIValidationError(
            f"Provider returned invalid assistant JSON: {error}."
        ) from error


def validate_grounded_response(
    response: AssistantResponse,
    attractions: Sequence[AIAttraction],
    knowledge: Sequence[KnowledgeRecord],
) -> AssistantResponse:
    attraction_ids = {item.id for item in attractions}
    knowledge_ids = {item.id for item in knowledge}
    if len(attraction_ids) != len(attractions):
        raise AIValidationError("Approved attraction context contains duplicate IDs.")
    if len(knowledge_ids) != len(knowledge):
        raise AIValidationError("Approved knowledge context contains duplicate IDs.")
    if attraction_ids.intersection(knowledge_ids):
        raise AIValidationError("Approved context IDs must be globally unique.")

    cited_attractions = _unique(response.source_attraction_ids)
    cited_records = _unique(response.source_record_ids)
    unknown_attractions = set(cited_attractions) - attraction_ids
    unknown_records = set(cited_records) - attraction_ids - knowledge_ids
    if unknown_attractions:
        raise AIValidationError(
            "Assistant cited unknown attraction IDs: "
            + ", ".join(sorted(unknown_attractions))
            + "."
        )
    if unknown_records:
        raise AIValidationError(
            "Assistant cited unknown record IDs: "
            + ", ".join(sorted(unknown_records))
            + "."
        )
    missing_generic_citations = set(cited_attractions) - set(cited_records)
    if missing_generic_citations:
        raise AIValidationError(
            "Every cited attraction ID must also appear in source_record_ids."
        )
    if response.status == "ok":
        if not response.answer.strip():
            raise AIValidationError("A successful assistant answer cannot be empty.")
        if not cited_records:
            raise AIValidationError("A successful grounded answer requires a source ID.")
    elif cited_attractions or cited_records:
        raise AIValidationError(
            "Refused, error, or insufficient-context responses must not cite records."
        )
    return response.model_copy(
        update={
            "source_attraction_ids": cited_attractions,
            "source_record_ids": cited_records,
        }
    )


def _unique(values: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(values))

