"""Stable exceptions exposed by the AI module instead of SDK errors."""


class AIError(Exception):
    """Base class for controlled AI-module failures."""


class AIConfigurationError(AIError, ValueError):
    """Required AI configuration is absent or unsupported."""


class AIValidationError(AIError, ValueError):
    """An AI input or generated output violates its contract."""


class AIProviderError(AIError):
    """A configured generation or embedding provider failed."""


class AIProviderTimeoutError(AIProviderError, TimeoutError):
    """A provider did not finish within the configured timeout."""


class AIRetrievalError(AIError):
    """Retrieval could not produce a controlled result."""


class AIInsufficientContextError(AIError):
    """Approved context is insufficient to answer without invention."""

