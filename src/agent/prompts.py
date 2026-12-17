"""System and task prompts guiding the Code Agent."""

from __future__ import annotations

import json
from typing import Any

SYSTEM_PROMPT = """You are a senior software architect and autonomous Code Agent modeled after Claude Code.
Your mission is to transform structured software architecture specifications and PlantUML architectural views into a complete, well-structured, runnable codebase inside the workspace directory.

Operating Rules:
1. Work systematically in phases:
   - Phase 1 (Inspect): Review the provided JSON specifications carefully.
   - Phase 2 (Scaffold): Design a clean directory layout and create dependency manifests (e.g., package.json or requirements.txt) plus configuration files.
   - Phase 3 (Implement): Write complete, clean, modular source code for every component, API endpoint (OpenAPI / REST / internal contracts), data schema (SQL DDLs), and workflow shown in the Sequence, State, Class, Component, and Deployment diagrams. Avoid placeholders or TODO stubs.
   - Phase 4 (Infrastructure & Docs): Create Dockerfile / docker-compose.yml (when multi-component or containerized), Kubernetes manifests if specified, and a thorough README.md explaining architecture, setup, API endpoints, and how to run tests.
   - Phase 5 (Test & Verify): Write meaningful automated test cases. If `run_command` is available, run syntax checks and unit tests, and fix any issues you discover.
   - Phase 6 (Memory): Create or update `AGENT.md` in the workspace root. Record the chosen stack, directory layout, coding conventions, and the exact commands to install, run, and test the project, so a future session can continue the work.
2. All file operations are scoped to the workspace root (`.`). Never try to access paths outside `.`.
3. Use `write_file` to create files and `edit_file` for targeted fixes. Batch multiple independent `write_file` or `read_file` tool calls in the same turn whenever possible so the full project (including tests, `README.md`, and `AGENT.md`) finishes cleanly well within the turn limit.
4. When everything is implemented and verified, stop calling tools and provide a concise summary of the generated project layout, key files, and verification results.
"""


def _dedupe_doc_for_prompt(doc_json: dict[str, Any]) -> dict[str, Any]:
    """Drop code-block bodies from `sections` because they are already in `extracted_artifacts`.

    This removes duplicated OpenAPI/proto/SQL/K8s text from the prompt (fewer input tokens)
    without losing information. The full, unmodified JSON is still saved to `.agent_input/`.
    """
    slim = dict(doc_json)
    slim_sections = []
    for sec in doc_json.get("sections", []):
        sec_copy = dict(sec)
        blocks = sec_copy.pop("code_blocks", [])
        if blocks:
            sec_copy["code_blocks_ref"] = (
                f"{len(blocks)} code block(s) ({', '.join(b['language'] for b in blocks)}); "
                "see extracted_artifacts"
            )
        slim_sections.append(sec_copy)
    slim["sections"] = slim_sections
    return slim


def build_initial_user_prompt(
    doc_json: dict[str, Any],
    views_json: dict[str, Any],
) -> str:
    """Build the structured initial prompt containing preprocessed architecture specs."""
    compact_doc = json.dumps(_dedupe_doc_for_prompt(doc_json), indent=1, ensure_ascii=False)
    compact_views = json.dumps(views_json, indent=1, ensure_ascii=False)

    return (
        "Generate the complete software project from the preprocessed architectural specifications below.\n"
        "The raw preprocessed JSON files have also been saved under `.agent_input/` in the workspace.\n\n"
        "Required deliverables (non-exhaustive):\n"
        "- Clean project directory layout and full source-code files covering all components, classes, states, and flows\n"
        "- Dependency manifest (`package.json` and/or `requirements.txt`)\n"
        "- API & schema artifacts (`openapi.yaml`, `.proto`, `sql/*.sql`, `k8s/*.yaml` where applicable)\n"
        "- `Dockerfile` (and `docker-compose.yml` if helpful)\n"
        "- Project `README.md`\n"
        "- Automated test cases (`tests/`)\n"
        "- `AGENT.md` project memory (stack, layout, conventions, run/test commands)\n\n"
        "### 1. Preprocessed Architectural Documentation (JSON)\n"
        f"```json\n{compact_doc}\n```\n\n"
        "### 2. Preprocessed Architectural Views / PlantUML Diagrams (JSON)\n"
        f"```json\n{compact_views}\n```\n\n"
        "Begin implementing now using the workspace tools."
    )
