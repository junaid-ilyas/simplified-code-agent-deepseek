"""Context compaction pipeline and JSONL transcript ground-truth logging."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_TOOL_RESULT_CHARS = 6000
MAX_HISTORY_CHARS = 420_000
COMPACT_KEEP_TAIL_MESSAGES = 16


class TranscriptLogger:
    """Appends structured session events to an audit-trail JSONL transcript."""

    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, event_type: str, payload: dict[str, Any]) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event_type,
            **payload,
        }
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")


class ContextManager:
    """Manages conversation history with micro-compaction and budget pruning."""

    def __init__(self, system_prompt: str, user_prompt: str, logger: TranscriptLogger | None = None) -> None:
        self.logger = logger
        self.messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    @staticmethod
    def compact_tool_output(output: str, limit: int = MAX_TOOL_RESULT_CHARS) -> str:
        """Micro-compact oversized tool outputs while retaining head and tail context."""
        if len(output) <= limit:
            return output
        head = limit // 2
        tail = limit // 3
        omitted = len(output) - head - tail
        return f"{output[:head]}\n\n... [{omitted} chars compacted; full details in transcript] ...\n\n{output[-tail:]}"

    def add_assistant_turn(
        self,
        content: str,
        tool_calls: list[dict[str, Any]] | None = None,
        reasoning_content: str = "",
    ) -> None:
        """Append an assistant turn.

        deepseek-v4-pro (thinking mode) requires the `reasoning_content` of prior assistant
        turns to be passed back whenever `tools` are present, otherwise the API returns 400.
        """
        msg: dict[str, Any] = {"role": "assistant", "content": content or ""}
        if reasoning_content:
            msg["reasoning_content"] = reasoning_content
        if tool_calls:
            msg["tool_calls"] = tool_calls
        self.messages.append(msg)

    def add_tool_result(self, tool_call_id: str, name: str, raw_output: str) -> None:
        compacted = self.compact_tool_output(raw_output)
        self.messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "name": name,
                "content": compacted,
            }
        )

    def enforce_budget(self, written_files: list[str] | None = None) -> None:
        """Truncation-based compaction: drop oldest intermediate tool-turn groups when over budget.

        Keeps the system prompt, the full architecture spec, a deterministic manifest of files
        already written (preventing compaction-amnesia re-read loops), and the most recent turns.
        """
        total_chars = sum(len(json.dumps(m, ensure_ascii=False)) for m in self.messages)
        if total_chars <= MAX_HISTORY_CHARS or len(self.messages) <= COMPACT_KEEP_TAIL_MESSAGES + 2:
            return

        # Keep index 0 (system) and index 1 (initial architectural spec prompt), plus recent tail.
        preserved_head = self.messages[:2]
        preserved_tail = self.messages[-COMPACT_KEEP_TAIL_MESSAGES:]
        # Ensure preserved_tail does not begin with an orphaned 'tool' message.
        while preserved_tail and preserved_tail[0].get("role") == "tool":
            preserved_tail.pop(0)

        files_summary = ""
        if written_files:
            listed = ", ".join(written_files[:80])
            suffix = f" (+{len(written_files) - 80} more)" if len(written_files) > 80 else ""
            files_summary = f" Files already written in workspace: {listed}{suffix}."

        summary_note = {
            "role": "user",
            "content": (
                "[Context Compaction Notice]: Earlier intermediate turns were compacted to stay within "
                f"the working budget.{files_summary} Only read specific files when diagnosing an error; "
                "focus on finishing remaining deliverables and verifying tests."
            ),
        }
        self.messages = [*preserved_head, summary_note, *preserved_tail]
        if self.logger:
            self.logger.log("context_compacted", {"remaining_messages": len(self.messages)})
