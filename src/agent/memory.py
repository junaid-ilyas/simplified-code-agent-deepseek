"""AGENT.md project memory, modeled after Claude Code's CLAUDE.md instruction files.

Claude Code loads hierarchical CLAUDE.md files into the system prompt so that project
conventions persist across sessions. This simplified agent supports one or more `AGENT.md`
files, which are looked up (in priority order) in:

1. the output workspace (memory written by a previous run, or by the user), and
2. the folder that contains the input architecture documentation (user-authored guidance).

All files that are found are concatenated (input-folder guidance first, workspace memory last
so it has the final word) and injected into the system prompt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

MEMORY_FILENAME = "AGENT.md"
MAX_MEMORY_CHARS = 20_000


@dataclass
class ProjectMemory:
    """Loaded AGENT.md content and the files it came from."""

    text: str = ""
    sources: list[Path] = field(default_factory=list)

    @property
    def found(self) -> bool:
        return bool(self.text.strip())


def load_project_memory(output_dir: Path, input_dirs: list[Path] | None = None) -> ProjectMemory:
    """Collect AGENT.md files from the input folder(s) and the output workspace."""
    candidates: list[Path] = []
    for directory in input_dirs or []:
        candidates.append(directory / MEMORY_FILENAME)
    candidates.append(output_dir / MEMORY_FILENAME)

    seen: set[Path] = set()
    parts: list[str] = []
    sources: list[Path] = []
    for path in candidates:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved in seen or not resolved.is_file():
            continue
        seen.add(resolved)
        text = resolved.read_text(encoding="utf-8", errors="replace").strip()
        if not text:
            continue
        sources.append(resolved)
        parts.append(f"<!-- AGENT.md from {resolved.parent.name or resolved.parent} -->\n{text}")

    combined = "\n\n".join(parts)
    if len(combined) > MAX_MEMORY_CHARS:
        combined = combined[:MAX_MEMORY_CHARS] + "\n... [AGENT.md truncated]"
    return ProjectMemory(text=combined, sources=sources)


def build_memory_section(memory: ProjectMemory) -> str:
    """Render loaded memory as a system-prompt section."""
    if not memory.found:
        return ""
    return (
        "\n\n# Project Memory (AGENT.md)\n"
        "The following instructions come from AGENT.md files. Follow them; they override the "
        "default operating rules where they conflict.\n\n"
        f"{memory.text}\n"
    )
