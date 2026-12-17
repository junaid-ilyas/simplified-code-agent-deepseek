"""Turn-based ReAct query_loop orchestrating DeepSeek and workspace tools."""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from src.parsers import parse_architecture_doc, parse_architecture_views

from .context import ContextManager, TranscriptLogger
from .llm_client import DeepSeekClient
from .memory import build_memory_section, load_project_memory
from .prompts import SYSTEM_PROMPT, build_initial_user_prompt
from .tools import WorkspaceToolkit

EventCallback = Callable[[str, dict[str, Any]], None]


@dataclass
class AgentResult:
    """Final outcome summary returned when the agent loop finishes."""

    success: bool
    cancelled: bool
    turns_used: int
    total_tokens: int
    written_files: list[str] = field(default_factory=list)
    final_message: str = ""
    error: str = ""
    incomplete: bool = False
    deliverables: dict[str, bool] = field(default_factory=dict)


class CodeAgentRunner:
    """Coordinates preprocessing, DeepSeek ReAct turns, tool execution, and logging."""

    def __init__(
        self,
        llm_client: DeepSeekClient,
        output_dir: Path,
        allow_commands: bool = True,
        max_turns: int = 40,
        on_event: EventCallback | None = None,
    ) -> None:
        self.llm_client = llm_client
        self.output_dir = output_dir.resolve()
        self.allow_commands = allow_commands
        self.max_turns = max_turns
        self.on_event = on_event

    def _emit(self, event_type: str, **data: Any) -> None:
        if self.on_event:
            self.on_event(event_type, data)

    def run(
        self,
        doc_path: Path,
        view_path: Path,
        cancel_event: threading.Event | None = None,
    ) -> AgentResult:
        """Preprocess inputs and execute the multi-turn ReAct generation loop."""
        cancel = cancel_event or threading.Event()
        toolkit = WorkspaceToolkit(self.output_dir, allow_commands=self.allow_commands)
        logger = TranscriptLogger(self.output_dir / ".agent_logs" / "transcript.jsonl")

        try:
            self._emit("status", message="Preprocessing architecture inputs...")
            doc_json = parse_architecture_doc(doc_path)
            views_json = parse_architecture_views(view_path)

            input_cache_dir = self.output_dir / ".agent_input"
            input_cache_dir.mkdir(parents=True, exist_ok=True)
            (input_cache_dir / "architecture_spec.json").write_text(
                json.dumps(doc_json, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            (input_cache_dir / "architecture_views.json").write_text(
                json.dumps(views_json, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            self._emit(
                "log",
                message=(
                    f"Preprocessed {doc_path.name} ({len(doc_json['sections'])} sections) and "
                    f"{view_path.name} ({views_json['diagram_count']} PlantUML diagrams)."
                ),
            )
        except Exception as exc:
            return AgentResult(
                success=False,
                cancelled=False,
                turns_used=0,
                total_tokens=0,
                error=f"Preprocessing failed: {exc}",
            )

        logger.log(
            "session_start",
            {
                "model": self.llm_client.model,
                "doc_path": str(doc_path),
                "view_path": str(view_path),
                "output_dir": str(self.output_dir),
            },
        )

        memory = load_project_memory(self.output_dir, [doc_path.resolve().parent])
        if memory.found:
            names = ", ".join(str(p) for p in memory.sources)
            self._emit("log", message=f"Loaded project memory (AGENT.md): {names}")
            logger.log("memory_loaded", {"sources": [str(p) for p in memory.sources]})

        ctx = ContextManager(
            system_prompt=SYSTEM_PROMPT + build_memory_section(memory),
            user_prompt=build_initial_user_prompt(doc_json, views_json),
            logger=logger,
        )
        tool_schemas = toolkit.get_tool_schemas()
        total_tokens = 0
        final_message = ""

        for turn in range(1, self.max_turns + 1):
            if cancel.is_set():
                logger.log("session_cancelled", {"turn": turn})
                return AgentResult(
                    success=False,
                    cancelled=True,
                    turns_used=turn - 1,
                    total_tokens=total_tokens,
                    written_files=sorted(toolkit.written_files),
                    final_message="Execution cancelled by user.",
                )

            self._emit("status", message=f"Turn {turn}/{self.max_turns}: querying {self.llm_client.model}...")
            ctx.enforce_budget(written_files=sorted(toolkit.written_files))

            streamed = {"content": False}

            def on_delta(kind: str, text: str, _turn: int = turn) -> None:
                if kind == "content":
                    streamed["content"] = True
                self._emit("delta", kind=kind, text=text, turn=_turn)

            self._emit("turn_start", turn=turn)
            try:
                resp = self.llm_client.complete(ctx.messages, tools=tool_schemas, on_delta=on_delta)
            except Exception as exc:
                self._emit("turn_end", turn=turn)
                logger.log("llm_error", {"turn": turn, "error": str(exc)})
                return AgentResult(
                    success=False,
                    cancelled=False,
                    turns_used=turn,
                    total_tokens=total_tokens,
                    written_files=sorted(toolkit.written_files),
                    error=f"DeepSeek API error on turn {turn}: {exc}",
                )
            self._emit("turn_end", turn=turn)

            total_tokens += resp.total_tokens
            self._emit("tokens", total_tokens=total_tokens, turn=turn)

            serialized_tcs = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": tc.arguments_json},
                }
                for tc in resp.tool_calls
            ]
            ctx.add_assistant_turn(resp.content, serialized_tcs or None, reasoning_content=resp.reasoning_content)
            logger.log(
                "assistant_turn",
                {
                    "turn": turn,
                    "reasoning_content": resp.reasoning_content,
                    "content": resp.content,
                    "tool_calls": serialized_tcs,
                    "prompt_tokens": resp.prompt_tokens,
                    "completion_tokens": resp.completion_tokens,
                    "tokens": resp.total_tokens,
                },
            )

            if resp.content.strip() and not streamed["content"]:
                self._emit("log", message=f"[Assistant Turn {turn}] {resp.content.strip()}")

            if not resp.tool_calls:
                final_message = resp.content.strip()
                logger.log("session_complete", {"turns": turn, "total_tokens": total_tokens})
                return AgentResult(
                    success=True,
                    cancelled=False,
                    turns_used=turn,
                    total_tokens=total_tokens,
                    written_files=sorted(toolkit.written_files),
                    final_message=final_message or "Code generation completed.",
                    deliverables=check_deliverables(self.output_dir),
                )

            for tc in resp.tool_calls:
                if cancel.is_set():
                    # Keep the transcript well-formed: every tool_call gets a tool result.
                    ctx.add_tool_result(tc.id, tc.name, "Skipped: execution cancelled by user.")
                    continue
                preview_args = tc.arguments_json if len(tc.arguments_json) <= 180 else tc.arguments_json[:180] + "..."
                self._emit("log", message=f"  -> Tool `{tc.name}` {preview_args}")
                result_str = toolkit.execute(tc.name, tc.arguments_json)
                ctx.add_tool_result(tc.id, tc.name, result_str)
                logger.log("tool_result", {"turn": turn, "tool": tc.name, "result": result_str[:2000]})
                first_line = result_str.splitlines()[0] if result_str else "OK"
                self._emit("log", message=f"     <- {first_line}")

        logger.log("max_turns_reached", {"max_turns": self.max_turns, "total_tokens": total_tokens})
        return AgentResult(
            success=False,
            cancelled=False,
            turns_used=self.max_turns,
            total_tokens=total_tokens,
            written_files=sorted(toolkit.written_files),
            final_message="Reached maximum turn limit before the agent finished; output may be incomplete.",
            error=f"Agent did not finish within {self.max_turns} turns (partial output kept).",
            incomplete=True,
            deliverables=check_deliverables(self.output_dir),
        )


DELIVERABLE_CHECKS: dict[str, tuple[str, ...]] = {
    "README.md": ("README.md",),
    "Dependency manifest": ("package.json", "requirements.txt", "pyproject.toml", "pom.xml", "go.mod"),
    "Dockerfile": ("Dockerfile",),
    "AGENT.md": ("AGENT.md",),
}


def check_deliverables(output_dir: Path) -> dict[str, bool]:
    """Check which of the required deliverables exist in the generated workspace."""
    results = {label: any((output_dir / name).is_file() for name in names) for label, names in DELIVERABLE_CHECKS.items()}
    test_dirs = [output_dir / "tests", output_dir / "test", output_dir / "__tests__"]
    results["Test cases"] = any(d.is_dir() and any(p.is_file() for p in d.rglob("*")) for d in test_dirs) or any(
        p.is_file() for p in output_dir.rglob("*.test.*") if "node_modules" not in p.parts
    )
    results["Source code"] = any(
        p.is_file()
        for p in output_dir.rglob("*")
        if p.suffix in (".js", ".ts", ".py", ".java", ".go")
        and not {"tests", "test", "__tests__", "node_modules", ".agent_input"} & set(p.relative_to(output_dir).parts)
    )
    return results
