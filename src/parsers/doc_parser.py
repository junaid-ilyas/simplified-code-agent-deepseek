"""Preprocessor converting Architecture_Documentation.md into structured JSON."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
FENCE_START_RE = re.compile(r"^```([A-Za-z0-9_+-]*)\s*$")
TABLE_SEP_RE = re.compile(r"^\|\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")


def _parse_markdown_table(lines: list[str]) -> list[dict[str, str]]:
    """Convert a Markdown pipe table into a list of row dictionaries."""
    if len(lines) < 2:
        return []
    headers = [cell.strip() for cell in lines[0].strip().strip("|").split("|")]
    rows: list[dict[str, str]] = []
    start_idx = 2 if TABLE_SEP_RE.match(lines[1].strip()) else 1
    for line in lines[start_idx:]:
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        while len(cells) < len(headers):
            cells.append("")
        rows.append(dict(zip(headers, cells[: len(headers)])))
    return rows


def _extract_key_values(text: str) -> dict[str, str]:
    """Extract `Key: Value` metadata lines outside code blocks."""
    kv: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip().lstrip("*- ").strip()
        if ":" in stripped and not stripped.startswith("|"):
            key, val = stripped.split(":", 1)
            key_clean = key.strip()
            val_clean = val.strip()
            if key_clean and val_clean and len(key_clean) <= 60:
                if not key_clean.startswith(("http", "https")):
                    kv[key_clean] = val_clean
    return kv


def parse_architecture_doc(source: str | Path) -> dict[str, Any]:
    """Parse an Architecture_Documentation.md file or string into structured JSON."""
    if isinstance(source, Path):
        text = source.read_text(encoding="utf-8")
        source_name = source.name
    else:
        text = source
        source_name = "Architecture_Documentation.md"

    lines = text.splitlines()
    sections: list[dict[str, Any]] = []
    current_section: dict[str, Any] = {
        "level": 0,
        "title": "Preamble",
        "path": ["Preamble"],
        "text_lines": [],
        "bullets": [],
        "tables": [],
        "code_blocks": [],
    }
    heading_stack: list[tuple[int, str]] = []

    i = 0
    while i < len(lines):
        line = lines[i]

        # Fenced code blocks
        fence_match = FENCE_START_RE.match(line.strip())
        if fence_match:
            lang = fence_match.group(1).lower() or "text"
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and lines[i].strip() != "```":
                code_lines.append(lines[i])
                i += 1
            current_section["code_blocks"].append(
                {
                    "language": lang,
                    "content": "\n".join(code_lines),
                    "section": current_section["title"],
                }
            )
            i += 1
            continue

        # Headings
        heading_match = HEADING_RE.match(line)
        if heading_match:
            if (
                current_section["text_lines"]
                or current_section["tables"]
                or current_section["code_blocks"]
                or current_section["level"] > 0
            ):
                sections.append(_finalize_section(current_section))

            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, title))

            current_section = {
                "level": level,
                "title": title,
                "path": [t for _, t in heading_stack],
                "text_lines": [],
                "bullets": [],
                "tables": [],
                "code_blocks": [],
            }
            i += 1
            continue

        # Markdown tables
        if line.strip().startswith("|") and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1].strip()):
            table_lines = [line]
            i += 1
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            parsed_table = _parse_markdown_table(table_lines)
            if parsed_table:
                current_section["tables"].append(parsed_table)
            continue

        # Bullet items
        stripped = line.strip()
        if stripped.startswith(("* ", "- ")) or re.match(r"^\d+\.\s+", stripped):
            current_section["bullets"].append(re.sub(r"^([*-]|\d+\.)\s+", "", stripped))

        if stripped:
            current_section["text_lines"].append(stripped)
        i += 1

    if current_section["text_lines"] or current_section["tables"] or current_section["code_blocks"]:
        sections.append(_finalize_section(current_section))

    return _build_structured_summary(source_name, sections)


def _finalize_section(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a parsed section dictionary."""
    body = "\n".join(raw["text_lines"])
    return {
        "level": raw["level"],
        "title": raw["title"],
        "path": raw["path"],
        "body": body,
        "bullets": raw["bullets"],
        "tables": raw["tables"],
        "code_blocks": raw["code_blocks"],
        "metadata": _extract_key_values(body),
    }


def _build_structured_summary(source_name: str, sections: list[dict[str, Any]]) -> dict[str, Any]:
    """Assemble high-level extracted artifacts alongside full structured sections."""
    components: list[dict[str, str]] = []
    traceability_matrix: list[dict[str, str]] = []
    risks: list[dict[str, str]] = []
    qa_coverage: list[dict[str, str]] = []
    deliverables_list: list[str] = []
    artifacts_by_type: dict[str, list[dict[str, str]]] = {
        "openapi": [],
        "proto": [],
        "sql": [],
        "kubernetes": [],
        "csv": [],
        "other": [],
    }
    assumptions: list[str] = []
    open_questions: list[str] = []
    review_checklist: list[str] = []

    for sec in sections:
        title_lower = sec["title"].lower()

        if "architecture overview" in title_lower:
            for bullet in sec["bullets"]:
                if ":" in bullet:
                    name, desc = bullet.split(":", 1)
                    components.append({"name": name.strip(), "responsibility": desc.strip()})

        if "traceability" in title_lower:
            for tbl in sec["tables"]:
                traceability_matrix.extend(tbl)

        if "executive summary" in title_lower:
            for tbl in sec["tables"]:
                if tbl and "Risk" in tbl[0]:
                    risks.extend(tbl)
                elif tbl and any("ASR" in k or "NFR" in k for k in tbl[0]):
                    qa_coverage.extend(tbl)

        if "assumptions" in title_lower:
            assumptions.extend(sec["bullets"] or sec["body"].splitlines())

        if "question" in title_lower:
            open_questions.extend(sec["bullets"])

        if "how to review" in title_lower:
            review_checklist.extend(sec["bullets"])

        if "deliverables" in title_lower and sec["code_blocks"]:
            first_block = sec["code_blocks"][0]
            if first_block["language"] in ("markdown", "text", ""):
                deliverables_list.extend(
                    [line.strip() for line in first_block["content"].splitlines() if line.strip()]
                )

        for block in sec["code_blocks"]:
            lang = block["language"]
            content = block["content"]
            entry = {"section": " > ".join(sec["path"]), "language": lang, "content": content}
            if "openapi:" in content:
                artifacts_by_type["openapi"].append(entry)
            elif "kind: Deployment" in content or "apiVersion:" in content:
                artifacts_by_type["kubernetes"].append(entry)
            elif lang == "proto" or 'syntax = "proto' in content:
                artifacts_by_type["proto"].append(entry)
            elif lang == "sql" or "CREATE TABLE" in content.upper():
                artifacts_by_type["sql"].append(entry)
            elif lang == "csv":
                artifacts_by_type["csv"].append(entry)
            else:
                artifacts_by_type["other"].append(entry)

    return {
        "source_file": source_name,
        "summary": {
            "components": components,
            "traceability_matrix": traceability_matrix,
            "risks": risks,
            "qa_coverage": qa_coverage,
            "deliverables": deliverables_list,
            "assumptions": assumptions,
            "open_questions": open_questions,
            "review_checklist": review_checklist,
        },
        "extracted_artifacts": artifacts_by_type,
        "sections": sections,
    }
