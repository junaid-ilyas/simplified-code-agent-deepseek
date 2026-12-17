"""Tests for Architecture_Documentation.md structured JSON preprocessing."""

from pathlib import Path

from src.parsers import parse_architecture_doc

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_parse_real_architecture_doc() -> None:
    doc_path = ROOT_DIR / "Architecture_Documentation.md"
    result = parse_architecture_doc(doc_path)

    assert result["source_file"] == "Architecture_Documentation.md"
    assert len(result["sections"]) >= 12

    summary = result["summary"]
    component_names = {c["name"] for c in summary["components"]}
    assert {"GameComponent", "QuestionComponent", "UserComponent"}.issubset(component_names)

    req_ids = {row["Requirement ID"] for row in summary["traceability_matrix"]}
    assert {"FR-1", "NFR-1", "ASR-1"}.issubset(req_ids)

    artifacts = result["extracted_artifacts"]
    assert len(artifacts["openapi"]) >= 1
    assert len(artifacts["proto"]) >= 1
    assert len(artifacts["sql"]) >= 1
    assert len(artifacts["kubernetes"]) >= 1
    assert "package.json" in summary["deliverables"] or "openapi.yaml" in summary["deliverables"]
