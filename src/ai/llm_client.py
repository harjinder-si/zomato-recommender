"""Provider-agnostic LLM client; Groq is the default implementation."""

from __future__ import annotations

from typing import Protocol

from groq import Groq


class LlmError(RuntimeError):
    """Raised when the LLM provider call fails."""


class LlmClient(Protocol):
    def generate(self, *, system: str, user: str) -> str:
        """Return assistant text for a system + user chat turn."""


class GroqLlmClient:
    """Groq chat completions client (JSON-oriented restaurant ranking)."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 1024,
        timeout_seconds: float = 30.0,
    ) -> None:
        if not api_key:
            raise ValueError("Groq API key is required")
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._client = Groq(api_key=api_key, timeout=timeout_seconds)

    def generate(self, *, system: str, user: str) -> str:
        try:
            completion = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=self._temperature,
                max_tokens=self._max_tokens,
                response_format={"type": "json_object"},
            )
        except Exception as exc:  # noqa: BLE001 — normalize provider errors
            raise LlmError(f"Groq request failed: {exc}") from exc

        choices = completion.choices or []
        if not choices:
            raise LlmError("Groq returned no choices")
        content = choices[0].message.content
        if not content or not str(content).strip():
            raise LlmError("Groq returned empty content")
        return str(content)


class StaticLlmClient:
    """Test double that returns a fixed string (or raises)."""

    def __init__(self, responses: list[str] | None = None, *, error: Exception | None = None):
        self._responses = list(responses or [])
        self._error = error
        self.calls: list[dict[str, str]] = []

    def generate(self, *, system: str, user: str) -> str:
        self.calls.append({"system": system, "user": user})
        if self._error is not None:
            raise self._error
        if not self._responses:
            raise LlmError("StaticLlmClient has no responses left")
        return self._responses.pop(0)
