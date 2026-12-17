"""Preprocessor converting PlantUML diagrams in Architecture_View.md into JSON."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

VIEW_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
DIAGRAM_HEADING_RE = re.compile(r"^(\d+)\.\s+(.+?)\s*$")
STARTUML_RE = re.compile(r"^@startuml(?:\s+([A-Za-z0-9_.-]+))?\s*$")


def _parse_plantuml_entities(diagram_type: str, body_lines: list[str]) -> dict[str, Any]:
    """Extract structured entities and relationships from a PlantUML diagram body."""
    entities: dict[str, Any] = {
        "actors": [],
        "use_cases": [],
        "classes": [],
        "participants": [],
        "states": [],
        "packages": [],
        "artifacts": [],
        "nodes": [],
        "relationships": [],
        "messages": [],
    }

    current_class: dict[str, Any] | None = None
    current_package: dict[str, Any] | None = None

    for raw_line in body_lines:
        line = raw_line.strip()
        if not line or line.startswith(("'", "left to right", "top to bottom")):
            continue

        # Actors & Use cases
        m_actor = re.match(r'^actor\s+(\w+)(?:\s+as\s+"([^"]+)")?', line)
        if m_actor:
            entities["actors"].append({"id": m_actor.group(1), "label": m_actor.group(2) or m_actor.group(1)})
            continue

        m_uc = re.match(r'^usecase\s+"([^"]+)"\s+as\s+\(?(\w+)\)?', line)
        if m_uc:
            entities["use_cases"].append({"id": m_uc.group(2), "label": m_uc.group(1)})
            continue

        # Class definitions
        m_class = re.match(r"^class\s+(\w+)\s*\{?", line)
        if m_class:
            if current_package is not None:
                current_package["classes"].append(m_class.group(1))
            if line.endswith("{"):
                current_class = {"name": m_class.group(1), "fields": [], "methods": []}
            else:
                entities["classes"].append({"name": m_class.group(1), "fields": [], "methods": []})
            continue

        if current_class is not None:
            if line == "}":
                entities["classes"].append(current_class)
                current_class = None
            elif "(" in line and ")" in line:
                current_class["methods"].append(line)
            else:
                current_class["fields"].append(line)
            continue

        # Packages
        m_pkg = re.match(r"^package\s+(\w+)\s*\{", line)
        if m_pkg:
            current_package = {"name": m_pkg.group(1), "classes": []}
            continue
        if current_package is not None and line == "}":
            entities["packages"].append(current_package)
            current_package = None
            continue

        # Participants, states, artifacts, nodes
        m_part = re.match(r"^participant\s+(\w+)", line)
        if m_part:
            entities["participants"].append(m_part.group(1))
            continue

        m_state = re.match(r"^state\s+(\w+)", line)
        if m_state:
            entities["states"].append(m_state.group(1))
            continue

        m_art = re.match(r"^artifact\s+(\w+)", line)
        if m_art:
            entities["artifacts"].append(m_art.group(1))
            continue

        m_node = re.match(r"^node\s+(\w+)", line)
        if m_node:
            entities["nodes"].append(m_node.group(1))
            continue

        # Sequence / collaboration messages
        m_msg = re.match(r"^(\w+)\s*-+>>?\s*(\w+)\s*:\s*(.+)$", line)
        if m_msg:
            entities["messages"].append(
                {
                    "from": m_msg.group(1),
                    "to": m_msg.group(2),
                    "message": m_msg.group(3).strip(),
                }
            )
            continue

        # Generic relationships (--, -->, --*, etc.)
        m_rel = re.match(r"^(\[?\*?\]?|\w+|\(\w+\))\s*(--\*|--o|-->|--)\s*(\w+|\(\w+\))(?:\s*:\s*(.+))?$", line)
        if m_rel:
            entities["relationships"].append(
                {
                    "source": m_rel.group(1).strip("()"),
                    "connector": m_rel.group(2),
                    "target": m_rel.group(3).strip("()"),
                    "label": (m_rel.group(4) or "").strip(),
                }
            )

    # Remove empty lists to keep JSON compact and readable
    return {k: v for k, v in entities.items() if v}


def parse_architecture_views(source: str | Path) -> dict[str, Any]:
    """Parse Architecture_View.md into structured 4+1 view and PlantUML diagram JSON."""
    if isinstance(source, Path):
        text = source.read_text(encoding="utf-8")
        source_name = source.name
    else:
        text = source
        source_name = "Architecture_View.md"

    lines = text.splitlines()
    views: dict[str, list[dict[str, Any]]] = {}
    diagrams: list[dict[str, Any]] = []

    current_view = "GeneralView"
    current_label = "Diagram"
    current_diagram_type = "Unknown"

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        view_match = VIEW_HEADING_RE.match(line)
        if view_match:
            current_view = view_match.group(1).strip()
            views.setdefault(current_view, [])
            i += 1
            continue

        diag_match = DIAGRAM_HEADING_RE.match(line)
        if diag_match:
            current_label = diag_match.group(2).strip()
            current_diagram_type = current_label.split("—")[0].split("-")[0].strip()
            i += 1
            continue

        start_match = STARTUML_RE.match(line)
        if start_match:
            diagram_name = start_match.group(1) or f"Diagram_{len(diagrams) + 1}"
            body_lines: list[str] = []
            i += 1
            while i < len(lines) and lines[i].strip() != "@enduml":
                body_lines.append(lines[i])
                i += 1

            parsed_entities = _parse_plantuml_entities(current_diagram_type, body_lines)
            diagram_entry = {
                "name": diagram_name,
                "view": current_view,
                "diagram_type": current_diagram_type,
                "label": current_label,
                "entities": parsed_entities,
                "raw_plantuml": "\n".join(body_lines),
            }
            diagrams.append(diagram_entry)
            views.setdefault(current_view, []).append(diagram_entry)
            i += 1
            continue

        i += 1

    return {
        "source_file": source_name,
        "diagram_count": len(diagrams),
        "views": views,
        "diagrams": diagrams,
    }
