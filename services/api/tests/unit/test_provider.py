import pytest

from app.ai.provider import (AIRequest, FakeAIProvider, get_ai_provider,)


@pytest.mark.asyncio
async def test_fake_provider_is_deterministic() -> None:
    provider = FakeAIProvider()

    request = AIRequest(
        prompt="Recommend an attraction in Zanzibar.",
        context=[
            {
                "id": "place-001",
                "name": "Jozani Forest",
            }
        ],
    )

    first_response = await provider.generate(request)
    second_response = await provider.generate(request)

    assert first_response == second_response
    assert first_response.success is True
    assert first_response.provider == "fake"
    assert first_response.model == "jahazi-fake-v1"
    assert first_response.metadata["context_records_received"] == 1


@pytest.mark.asyncio
async def test_fake_provider_rejects_empty_prompt() -> None:
    provider = FakeAIProvider()

    response = await provider.generate(
        AIRequest(prompt="   ")
    )

    assert response.success is False
    assert response.error_code == "EMPTY_PROMPT"
    assert response.content == ""


@pytest.mark.asyncio
async def test_fake_provider_requires_no_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    provider = FakeAIProvider()

    response = await provider.generate(
        AIRequest(prompt="Test request")
    )

    assert response.success is True

def test_provider_factory_uses_fake_provider_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(
        "AI_PROVIDER",
        raising=False,
    )

    provider = get_ai_provider()

    assert isinstance(
        provider,
        FakeAIProvider,
    )


def test_provider_factory_reads_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "AI_PROVIDER",
        "fake",
    )

    provider = get_ai_provider()

    assert isinstance(
        provider,
        FakeAIProvider,
    )


def test_provider_factory_rejects_unknown_provider() -> None:
    with pytest.raises(
        ValueError,
        match="Unsupported AI provider",
    ):
        get_ai_provider(
            "unknown-provider"
        )
@pytest.mark.asyncio
async def test_gemini_provider_converts_timeout_to_provider_error() -> None:
    from app.ai.provider import GeminiAIProvider

    provider = object.__new__(GeminiAIProvider)
    provider._model = "gemini-test"

    class FakeModels:
        def generate_content(self, **kwargs):
            raise TimeoutError("AI provider timed out")

    class FakeClient:
        models = FakeModels()

    provider._client = FakeClient()

    response = await provider.generate(
        AIRequest(prompt="Tell me about Stone Town")
    )

    assert response.success is False
    assert response.error_code == "PROVIDER_ERROR"
    assert response.content == ""
    assert response.provider == "gemini"

@pytest.mark.asyncio
async def test_gemini_provider_converts_invalid_output_to_provider_error() -> None:
    from app.ai.provider import GeminiAIProvider

    provider = object.__new__(GeminiAIProvider)
    provider._model = "gemini-test"

    class InvalidResponse:
        pass

    class FakeModels:
        def generate_content(self, **kwargs):
            return InvalidResponse()

    class FakeClient:
        models = FakeModels()

    provider._client = FakeClient()

    response = await provider.generate(
        AIRequest(prompt="Tell me about Stone Town")
    )

    assert response.success is False
    assert response.error_code == "PROVIDER_ERROR"
    assert response.content == ""
    assert response.provider == "gemini"
