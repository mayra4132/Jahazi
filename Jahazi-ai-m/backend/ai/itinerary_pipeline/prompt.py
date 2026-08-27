"""Versioned, provider-neutral itinerary prompt construction."""

from __future__ import annotations

import json
from collections.abc import Sequence

from ai.contracts import AIAttraction, AIRequest, ItineraryRequest, ItineraryResponse

ITINERARY_PROMPT_VERSION = "jahazi-itinerary-v1"


class ItineraryPromptBuilder:
    """Build prompts using only validated requests and approved candidates."""

    def build(
        self,
        request: ItineraryRequest,
        candidates: Sequence[AIAttraction],
        *,
        correction: str | None = None,
    ) -> AIRequest:
        candidate_payload = [
            candidate.model_dump(mode="json", exclude_none=True)
            for candidate in candidates
        ]
        request_payload = request.model_dump(mode="json", exclude_none=True)
        schema = ItineraryResponse.model_json_schema()
        prompt_parts = [
            "Create a grounded Zanzibar itinerary from the request and the "
            "approved attraction candidates below.",
            "Use only candidate attraction IDs. Copy names, areas, and known "
            "costs exactly. Never infer missing costs, opening times, or facts.",
            f"Trip request:\n{json.dumps(request_payload, sort_keys=True)}",
            f"Approved candidates:\n{json.dumps(candidate_payload, sort_keys=True)}",
            "Return one JSON object only, with no Markdown or commentary, that "
            "matches this JSON Schema:",
            json.dumps(schema, sort_keys=True),
        ]
        if correction:
            prompt_parts.extend(
                [
                    "The previous output was rejected. Correct all of these "
                    f"validation problems: {correction}",
                    "Generate the complete JSON object again.",
                ]
            )
        return AIRequest(
            prompt="\n\n".join(prompt_parts),
            system_instruction=(
                "You are the JAHAZI itinerary planner. Ground every itinerary "
                "item in the supplied approved records and return strict JSON."
            ),
            context=candidate_payload,
            metadata={
                "prompt_version": ITINERARY_PROMPT_VERSION,
                "candidate_count": len(candidate_payload),
            },
        )

