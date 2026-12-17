"""DeepSeek API client wrapper with streaming, tool-calling support, and retry handling."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable

from openai import APIConnectionError, APIError, APITimeoutError, OpenAI, RateLimitError

# Callback invoked for each streamed fragment: (kind, text) where kind is "reasoning" or "content".
DeltaCallback = Callable[[str, str], None]


@dataclass
class ToolCallRequest:
    """Normalized tool call emitted by the LLM."""

    id: str
    name: str
    arguments_json: str


@dataclass
class LLMResponse:
    """Normalized completion response from DeepSeek."""

    content: str
    reasoning_content: str = ""
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class DeepSeekClient:
    """Client for deepseek-v4-pro via the official OpenAI-compatible DeepSeek API.

    deepseek-v4-pro runs in thinking mode by default. In thinking mode with tools, the
    `reasoning_content` of every prior assistant turn must be sent back to the API; this
    client returns it in `LLMResponse.reasoning_content` so the context manager can do so.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model: str = "deepseek-v4-pro",
        timeout: float = 300.0,
        max_retries: int = 3,
        stream: bool = True,
    ) -> None:
        if not api_key.strip():
            raise ValueError("DeepSeek API key must not be empty.")
        self.model = model
        self.max_retries = max_retries
        self.stream = stream
        self._client = OpenAI(
            api_key=api_key.strip(),
            base_url=base_url.rstrip("/"),
            timeout=timeout,
        )

    def build_request(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Build the chat.completions request kwargs."""
        kwargs: dict[str, Any] = {"model": self.model, "messages": messages}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        if self.stream:
            kwargs["stream"] = True
            kwargs["stream_options"] = {"include_usage": True}
        return kwargs

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        on_delta: DeltaCallback | None = None,
    ) -> LLMResponse:
        """Send a chat completion turn with optional tool definitions (streamed by default)."""
        kwargs = self.build_request(messages, tools)

        for attempt in range(self.max_retries):
            try:
                resp = self._client.chat.completions.create(**kwargs)
                if self.stream:
                    return self._consume_stream(resp, on_delta)
                return self._parse_response(resp)
            except (RateLimitError, APIConnectionError, APITimeoutError):
                if attempt < self.max_retries - 1:
                    if on_delta:
                        on_delta("notice", f"\n[connection issue, retrying ({attempt + 2}/{self.max_retries})]\n")
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise
            except APIError:
                raise
        raise RuntimeError("DeepSeek completion failed unexpectedly.")

    @staticmethod
    def _parse_response(resp: Any) -> LLMResponse:
        msg = resp.choices[0].message
        tool_calls = [
            ToolCallRequest(id=tc.id, name=tc.function.name, arguments_json=tc.function.arguments or "{}")
            for tc in (getattr(msg, "tool_calls", None) or [])
        ]
        usage = getattr(resp, "usage", None)
        return LLMResponse(
            content=msg.content or "",
            reasoning_content=getattr(msg, "reasoning_content", "") or "",
            tool_calls=tool_calls,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
            total_tokens=getattr(usage, "total_tokens", 0) or 0,
        )

    @staticmethod
    def _consume_stream(stream: Any, on_delta: DeltaCallback | None) -> LLMResponse:
        """Accumulate streamed chunks into a single normalized LLMResponse."""
        content_parts: list[str] = []
        reasoning_parts: list[str] = []
        tool_acc: dict[int, dict[str, str]] = {}
        usage: Any = None

        for chunk in stream:
            if getattr(chunk, "usage", None):
                usage = chunk.usage
            if not getattr(chunk, "choices", None):
                continue
            delta = chunk.choices[0].delta
            if delta is None:
                continue

            reasoning = getattr(delta, "reasoning_content", None)
            if reasoning:
                reasoning_parts.append(reasoning)
                if on_delta:
                    on_delta("reasoning", reasoning)

            if getattr(delta, "content", None):
                content_parts.append(delta.content)
                if on_delta:
                    on_delta("content", delta.content)

            for tc in getattr(delta, "tool_calls", None) or []:
                slot = tool_acc.setdefault(tc.index, {"id": "", "name": "", "arguments": ""})
                if tc.id:
                    slot["id"] = tc.id
                fn = getattr(tc, "function", None)
                if fn is not None:
                    if fn.name:
                        slot["name"] += fn.name
                    if fn.arguments:
                        slot["arguments"] += fn.arguments

        tool_calls = [
            ToolCallRequest(id=s["id"], name=s["name"], arguments_json=s["arguments"] or "{}")
            for _, s in sorted(tool_acc.items())
        ]
        return LLMResponse(
            content="".join(content_parts),
            reasoning_content="".join(reasoning_parts),
            tool_calls=tool_calls,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
            total_tokens=getattr(usage, "total_tokens", 0) or 0,
        )
