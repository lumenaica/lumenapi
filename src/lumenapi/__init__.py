"""Python client for Lumen's hosted Aroura models."""

import os
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Literal, Sequence, TypedDict

import httpx

__all__ = ["ask", "Lumen", "LumenAPIError", "ChatCompletion", "ChatMessage", "Model", "Reasoning"]

Model = Literal["aroura-3.1", "aroura-3.2"]
Reasoning = Literal["none", "low", "high"]
API_URL = "https://lumen.baby/v1/"


class ChatMessage(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


class LumenAPIError(Exception):
    """A Lumen API or connection error."""

    def __init__(self, message: str, *, status_code: int | None = None, code: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


@dataclass(frozen=True)
class Message:
    role: str
    content: str | None


@dataclass(frozen=True)
class Choice:
    message: Message
    finish_reason: str | None


@dataclass(frozen=True)
class ChatCompletion:
    id: str
    model: str
    choices: list[Choice]
    usage: dict | None


class _Completions:
    def __init__(self, client: "Lumen"):
        self._client = client

    def create(
        self,
        *,
        messages: Sequence[ChatMessage],
        model: Model | None = None,
        reasoning: Reasoning | None = None,
    ) -> ChatCompletion:
        """Send chat history and return a response with choices and usage."""
        return self._client._create(messages, model, reasoning)


class Lumen:
    """Talk to Lumen using a funded developer API key."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        model: Model = "aroura-3.2",
        reasoning: Reasoning = "none",
    ):
        key = api_key if api_key is not None else os.environ.get("LUMEN_API_KEY")
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Pass a Lumen API key or set LUMEN_API_KEY.")
        self._validate(model, reasoning)
        self._model = model
        self._reasoning = reasoning
        self._http = httpx.Client(
            base_url=API_URL,
            headers={"Authorization": f"Bearer {key.strip()}"},
            timeout=httpx.Timeout(195.0, connect=10.0),
        )
        self.chat = SimpleNamespace(completions=_Completions(self))

    @staticmethod
    def _validate(model: Model, reasoning: Reasoning) -> None:
        if model not in ("aroura-3.1", "aroura-3.2"):
            raise ValueError("Choose aroura-3.1 or aroura-3.2.")
        if reasoning not in ("none", "low", "high"):
            raise ValueError("Choose none, low, or high reasoning.")

    def _create(
        self, messages: Sequence[ChatMessage], model: Model | None, reasoning: Reasoning | None
    ) -> ChatCompletion:
        selected_model = self._model if model is None else model
        selected_reasoning = self._reasoning if reasoning is None else reasoning
        self._validate(selected_model, selected_reasoning)
        if not messages:
            raise ValueError("Provide at least one message.")
        try:
            response = self._http.post("chat/completions", json={
                "model": selected_model,
                "reasoning_effort": selected_reasoning,
                "messages": list(messages),
            })
        except httpx.RequestError as error:
            raise LumenAPIError("Could not reach Lumen's API.") from error
        try:
            data = response.json()
        except ValueError:
            raise LumenAPIError("Lumen returned an unreadable response.", status_code=response.status_code) from None
        if not isinstance(data, dict):
            raise LumenAPIError("Lumen returned an unexpected response.", status_code=response.status_code)
        if not response.is_success:
            detail = data.get("error") or data.get("detail")
            if isinstance(detail, dict) and isinstance(detail.get("error"), dict):
                detail = detail["error"]
            if isinstance(detail, dict):
                raise LumenAPIError(
                    detail.get("message") or "Lumen rejected the request.",
                    status_code=response.status_code,
                    code=detail.get("code"),
                )
            raise LumenAPIError(
                detail if isinstance(detail, str) else "Lumen rejected the request.",
                status_code=response.status_code,
            )
        try:
            choices = [
                Choice(
                    Message(role=choice["message"]["role"], content=choice["message"].get("content")),
                    choice.get("finish_reason"),
                )
                for choice in data["choices"]
            ]
            if not choices:
                raise ValueError("Empty choices")
            return ChatCompletion(data["id"], data["model"], choices, data.get("usage"))
        except (KeyError, TypeError, AttributeError, ValueError):
            raise LumenAPIError("Lumen returned an unexpected completion.", status_code=response.status_code) from None

    def ask(self, prompt: str, *, model: Model | None = None, reasoning: Reasoning | None = None) -> str:
        """Send one prompt and return the assistant's answer."""
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Provide a non-empty prompt.")
        reply = self._create([{"role": "user", "content": prompt}], model, reasoning)
        return reply.choices[0].message.content or ""

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "Lumen":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()


def ask(
    prompt: str,
    *,
    api: str | None = None,
    model: Model = "aroura-3.2",
    reasoning: Reasoning = "none",
) -> str:
    """Send one prompt to Lumen and return the answer."""
    with Lumen(api_key=api, model=model, reasoning=reasoning) as client:
        return client.ask(prompt)
