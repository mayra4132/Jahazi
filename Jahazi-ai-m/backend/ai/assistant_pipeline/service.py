"""Safe provider orchestration for the grounded travel assistant."""

from __future__ import annotations

from collections.abc import Sequence

from ai.contracts import (
    AIAttraction,
    AssistantRequest,
    AssistantResponse,
    ConversationMessage,
    KnowledgeRecord,
)
from ai.exceptions import AIConfigurationError, AIProviderError, AIValidationError
from ai.providers import AIProvider

from .prompt import AssistantPromptBuilder
from .safety import evaluate_safety, safety_response
from .validation import parse_assistant_response, validate_grounded_response


class AssistantService:
    """Answer from supplied history and approved context without storing either."""

    def __init__(
        self,
        provider: AIProvider,
        *,
        prompt_builder: AssistantPromptBuilder | None = None,
        max_history_messages: int = 20,
        max_validation_attempts: int = 2,
    ) -> None:
        if max_history_messages < 0 or max_history_messages > 100:
            raise AIConfigurationError(
                "max_history_messages must be between 0 and 100."
            )
        if max_validation_attempts < 1 or max_validation_attempts > 3:
            raise AIConfigurationError(
                "max_validation_attempts must be between 1 and 3."
            )
        self._provider = provider
        self._prompt_builder = prompt_builder or AssistantPromptBuilder()
        self._max_history_messages = max_history_messages
        self._max_validation_attempts = max_validation_attempts

    async def answer(
        self,
        request: AssistantRequest,
        *,
        history: Sequence[ConversationMessage] = (),
        attractions: Sequence[AIAttraction] = (),
        knowledge: Sequence[KnowledgeRecord] = (),
    ) -> AssistantResponse:
        decision = evaluate_safety(request.message)
        if not decision.allowed:
            return safety_response(request, decision)

        approved_attractions = list(attractions)
        approved_knowledge = list(knowledge)
        if not approved_attractions and not approved_knowledge:
            return AssistantResponse(
                answer=(
                    "I do not have approved JAHAZI information to answer that "
                    "question reliably."
                ),
                status="insufficient_context",
                confidence="high",
                warnings=["approved_context_unavailable"],
            )
        recent_history = (
            list(history[-self._max_history_messages :])
            if self._max_history_messages
            else []
        )

        correction: str | None = None
        last_validation_error: AIValidationError | None = None
        for _ in range(self._max_validation_attempts):
            provider_request = self._prompt_builder.build(
                request,
                recent_history,
                approved_attractions,
                approved_knowledge,
                correction=correction,
            )
            response = await self._provider.generate(provider_request)
            if not response.success:
                code = response.error_code or "PROVIDER_FAILURE"
                raise AIProviderError(f"Assistant provider failed with {code}.")
            try:
                parsed = parse_assistant_response(response.content)
                return validate_grounded_response(
                    parsed, approved_attractions, approved_knowledge
                )
            except AIValidationError as error:
                last_validation_error = error
                correction = str(error)

        assert last_validation_error is not None
        raise AIValidationError(
            "Provider failed assistant validation after "
            f"{self._max_validation_attempts} attempts: {last_validation_error}"
        ) from last_validation_error

