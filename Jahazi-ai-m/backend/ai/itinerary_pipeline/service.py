"""Provider orchestration for grounded structured itineraries."""

from __future__ import annotations

from collections.abc import Sequence

from ai.contracts import AIAttraction, ItineraryRequest, ItineraryResponse
from ai.exceptions import (
    AIConfigurationError,
    AIInsufficientContextError,
    AIProviderError,
    AIValidationError,
)
from ai.providers import AIProvider

from .prompt import ItineraryPromptBuilder
from .ranking import rank_itinerary_candidates
from .validation import parse_itinerary_response, validate_grounded_itinerary


class ItineraryService:
    """Generate and validate an itinerary using supplied approved candidates."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        prompt_builder: ItineraryPromptBuilder | None = None,
        max_validation_attempts: int = 2,
    ) -> None:
        if max_validation_attempts < 1 or max_validation_attempts > 3:
            raise AIConfigurationError(
                "max_validation_attempts must be between 1 and 3."
            )
        self._provider = provider
        self._prompt_builder = prompt_builder or ItineraryPromptBuilder()
        self._max_validation_attempts = max_validation_attempts

    async def generate(
        self,
        request: ItineraryRequest,
        candidates: Sequence[AIAttraction],
    ) -> ItineraryResponse:
        approved_candidates = rank_itinerary_candidates(request, candidates)
        if not approved_candidates:
            raise AIInsufficientContextError(
                "No approved attraction candidates were supplied."
            )

        correction: str | None = None
        last_validation_error: AIValidationError | None = None
        for _ in range(self._max_validation_attempts):
            provider_request = self._prompt_builder.build(
                request,
                approved_candidates,
                correction=correction,
            )
            response = await self._provider.generate(provider_request)
            if not response.success:
                code = response.error_code or "PROVIDER_FAILURE"
                raise AIProviderError(f"Itinerary provider failed with {code}.")
            try:
                itinerary = parse_itinerary_response(response.content)
                return validate_grounded_itinerary(
                    itinerary, request, approved_candidates
                )
            except AIValidationError as error:
                last_validation_error = error
                correction = str(error)

        assert last_validation_error is not None
        raise AIValidationError(
            "Provider failed itinerary validation after "
            f"{self._max_validation_attempts} attempts: {last_validation_error}"
        ) from last_validation_error
