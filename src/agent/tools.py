"""Workspace-sandboxed tool registry modeled after Claude Code / claw-code."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

MAX_READ_LINES = 400
MAX_CMD_OUTPUT_CHARS = 8000

# Best-effort deny-list. It is NOT a security boundary: shell commands can be obfuscated in
# many ways. The real protections are (1) cwd pinned to the output directory, (2) a 60 s
# timeout, (3) the GUI toggle that disables `run_command` entirely, and (4) path-jailed file tools.
BLOCKED_COMMAND_PATTERNS = [
    re.compile(r"\brm\s+-[a-z]*[rf]", re.IGNORECASE),
    re.compile(r"\b(rmdir|rd)\s+/s\b", re.IGNORECASE),
    re.compile(r"\bdel\s+/[a-z]", re.IGNORECASE),
    re.compile(r"\b(erase)\b", re.IGNORECASE),
    re.compile(r"\bremove-item\b.*-recurse", re.IGNORECASE),
    re.compile(r"\bshutil\.rmtree\b", re.IGNORECASE),
    re.compile(r"\bformat(\.com)?\s+[a-z]:", re.IGNORECASE),
    re.compile(r"\b(diskpart|bcdedit|cipher\s+/w|takeown|icacls)\b", re.IGNORECASE),
    re.compile(r"\b(shutdown|stop-computer|restart-computer)\b", re.IGNORECASE),
    re.compile(r"\breg(\.exe)?\s+(add|delete|import)\b", re.IGNORECASE),
    re.compile(r"\bset-executionpolicy\b", re.IGNORECASE),
    re.compile(r"\b(powershell|pwsh)\b.*-e(nc|ncodedcommand)?\s", re.IGNORECASE),
    re.compile(r"\b(curl|wget|iwr)\b.*\|\s*(sh|bash|powershell|pwsh|iex)", re.IGNORECASE),
    re.compile(r"\b(invoke-webrequest|invoke-expression|iex|certutil|bitsadmin)\b", re.IGNORECASE),
]


class PathSecurityError(ValueError):
    """Raised when a tool attempts to access a path outside the output workspace."""


class WorkspaceToolkit:
    """Executes file and command tools strictly inside a target output directory."""

    def __init__(self, output_dir: Path, allow_commands: bool = True) -> None:
        self.root = output_dir.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.allow_commands = allow_commands
        self.written_files: set[str] = set()

    def resolve_safe_path(self, rel_or_subpath: str) -> Path:
        """Resolve a relative path and ensure it stays inside the sandbox root."""
        raw = (rel_or_subpath or ".").strip()
        candidate = Path(raw)
        if candidate.is_absolute():
            resolved = candidate.resolve()
        else:
            resolved = (self.root / candidate).resolve()

        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise PathSecurityError(f"Access denied outside output directory: {rel_or_subpath}") from exc
        return resolved

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        """Return OpenAI-format JSON tool schemas for deepseek-v4-pro."""
        schemas: list[dict[str, Any]] = [
            {
                "type": "function",
                "function": {
                    "name": "list_dir",
                    "description": "List files and subdirectories inside the output workspace.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "Relative directory path (default '.').",
                            }
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "Read a text file inside the output workspace with line numbers.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative file path."},
                            "start_line": {"type": "integer", "description": "1-based start line (default 1)."},
                            "end_line": {"type": "integer", "description": "1-based end line (default 250)."},
                        },
                        "required": ["path"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "write_file",
                    "description": "Create or overwrite a file in the output workspace. Automatically creates parent directories.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative path of the file to write."},
                            "content": {"type": "string", "description": "Full text content to write."},
                        },
                        "required": ["path", "content"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "edit_file",
                    "description": "Replace an exact text snippet inside an existing file in the output workspace.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Relative path of the file to edit."},
                            "old_text": {"type": "string", "description": "Exact existing text to replace."},
                            "new_text": {"type": "string", "description": "Replacement text."},
                        },
                        "required": ["path", "old_text", "new_text"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search_text",
                    "description": "Search for a substring or regex pattern across files in the output workspace.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "pattern": {"type": "string", "description": "Regex or text pattern to search."},
                            "path": {"type": "string", "description": "Relative directory or file path (default '.')."},
                        },
                        "required": ["pattern"],
                    },
                },
            },
        ]

        if self.allow_commands:
            schemas.append(
                {
                    "type": "function",
                    "function": {
                        "name": "run_command",
                        "description": (
                            "Execute a verification, syntax-check, or test command inside the output workspace "
                            "(e.g. 'node --check src/index.js', 'npm test', 'python -m pytest')."
                        ),
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "command": {"type": "string", "description": "Shell command to run in output_dir."}
                            },
                            "required": ["command"],
                        },
                    },
                }
            )
        return schemas

    def execute(self, name: str, arguments_json: str) -> str:
        """Dispatch a tool call safely and return a string result."""
        try:
            args = json.loads(arguments_json) if arguments_json.strip() else {}
        except json.JSONDecodeError as exc:
            return f"Error: invalid JSON arguments: {exc}"

        try:
            if name == "list_dir":
                return self._list_dir(args.get("path", "."))
            if name == "read_file":
                return self._read_file(
                    args["path"],
                    int(args.get("start_line", 1)),
                    int(args.get("end_line", 250)),
                )
            if name == "write_file":
                return self._write_file(args["path"], args["content"])
            if name == "edit_file":
                return self._edit_file(args["path"], args["old_text"], args["new_text"])
            if name == "search_text":
                return self._search_text(args["pattern"], args.get("path", "."))
            if name == "run_command":
                if not self.allow_commands:
                    return "Error: run_command is disabled by user configuration."
                return self._run_command(args["command"])
            return f"Error: unknown tool '{name}'."
        except (PathSecurityError, KeyError, OSError, ValueError, re.error) as exc:
            return f"Error: {exc}"

    def _list_dir(self, path: str) -> str:
        target = self.resolve_safe_path(path)
        if not target.exists():
            return f"Directory does not exist: {path}"
        if not target.is_dir():
            return f"Not a directory: {path}"

        entries: list[str] = []
        skip_dirs = {".agent_logs", "node_modules", ".git", "__pycache__", ".venv", "venv"}
        for item in sorted(target.rglob("*")):
            if skip_dirs & set(item.parts):
                continue
            rel = item.relative_to(self.root).as_posix()
            suffix = "/" if item.is_dir() else f" ({item.stat().st_size} B)"
            entries.append(f"{rel}{suffix}")
            if len(entries) >= 300:
                entries.append("... (truncated)")
                break
        return "\n".join(entries) if entries else "(empty directory)"

    def _read_file(self, path: str, start_line: int, end_line: int) -> str:
        target = self.resolve_safe_path(path)
        if not target.is_file():
            return f"File not found: {path}"
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        start = max(1, start_line)
        end = min(len(lines), max(start, min(end_line, start + MAX_READ_LINES - 1)))
        numbered = [f"{idx}: {lines[idx - 1]}" for idx in range(start, end + 1)]
        header = f"File: {target.relative_to(self.root).as_posix()} (lines {start}-{end} of {len(lines)})"
        return header + "\n" + "\n".join(numbered)

    def _write_file(self, path: str, content: str) -> str:
        target = self.resolve_safe_path(path)
        rel = target.relative_to(self.root).as_posix()
        if rel.startswith(".agent_logs/"):
            raise PathSecurityError("Cannot overwrite internal .agent_logs files.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        self.written_files.add(rel)
        return f"Wrote {len(content)} chars to {rel}"

    def _edit_file(self, path: str, old_text: str, new_text: str) -> str:
        target = self.resolve_safe_path(path)
        if not target.is_file():
            return f"File not found: {path}"
        rel = target.relative_to(self.root).as_posix()
        if rel.startswith(".agent_logs/"):
            raise PathSecurityError("Cannot edit internal .agent_logs files.")
        current = target.read_text(encoding="utf-8")
        count = current.count(old_text)
        if count == 0:
            return f"Error: old_text not found in {rel}"
        if count > 1:
            return f"Error: old_text matched {count} times in {rel}; provide more context."
        updated = current.replace(old_text, new_text, 1)
        target.write_text(updated, encoding="utf-8")
        self.written_files.add(rel)
        return f"Updated {rel}"

    def _search_text(self, pattern: str, path: str) -> str:
        target = self.resolve_safe_path(path)
        if not target.exists():
            return f"Path not found: {path}"
        regex = re.compile(pattern)
        matches: list[str] = []
        files = [target] if target.is_file() else sorted(p for p in target.rglob("*") if p.is_file())
        for file_path in files:
            if ".agent_logs" in file_path.parts or "node_modules" in file_path.parts:
                continue
            rel = file_path.relative_to(self.root).as_posix()
            for lineno, line in enumerate(file_path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if regex.search(line):
                    matches.append(f"{rel}:{lineno}: {line[:200]}")
                    if len(matches) >= 100:
                        matches.append("... (truncated)")
                        return "\n".join(matches)
        return "\n".join(matches) if matches else "No matches found."

    def _run_command(self, command: str) -> str:
        cmd = command.strip()
        if not cmd:
            return "Error: empty command."
        for pat in BLOCKED_COMMAND_PATTERNS:
            if pat.search(cmd):
                return f"Blocked unsafe command: {cmd}"
        if ".." in cmd and ("\\" in cmd or "/" in cmd):
            return "Blocked command containing parent-directory path traversal."

        proc = subprocess.Popen(
            cmd,
            cwd=str(self.root),
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            stdout, stderr = proc.communicate(timeout=60)
            combined = (stdout or "") + ("\n" + stderr if stderr else "")
            if len(combined) > MAX_CMD_OUTPUT_CHARS:
                combined = combined[:MAX_CMD_OUTPUT_CHARS] + "\n... (output truncated)"
            return f"Exit code: {proc.returncode}\n{combined.strip()}"
        except subprocess.TimeoutExpired:
            if sys.platform == "win32":
                # Kill the entire process tree so child processes spawned by cmd.exe don't hold pipes open.
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True,
                    check=False,
                )
            else:
                proc.kill()
            try:
                proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            return "Error: command timed out after 60 seconds."
