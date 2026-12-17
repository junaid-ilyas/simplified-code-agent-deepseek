"""Tests for Architecture_View.md PlantUML preprocessing."""

from pathlib import Path

from src.parsers import parse_architecture_views

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_parse_real_architecture_views() -> None:
    view_path = ROOT_DIR / "Architecture_View.md"
    result = parse_architecture_views(view_path)

    assert result["source_file"] == "Architecture_View.md"
    # 11 numbered UML view items expand to 13 @startuml blocks (Sequence1/2 and Collaboration1/2)
    assert result["diagram_count"] == 13

    views = result["views"]
    assert {"ScenarioView", "LogicView", "ProcessView", "DevelopmentView", "PhysicalView"}.issubset(views.keys())

    diagrams_by_name = {d["name"]: d for d in result["diagrams"]}
    assert "UseCaseDiagram" in diagrams_by_name
    assert "ClassDiagram" in diagrams_by_name
    assert "SequenceDiagram1" in diagrams_by_name
    assert "DeploymentDiagram" in diagrams_by_name

    class_names = {c["name"] for c in diagrams_by_name["ClassDiagram"]["entities"]["classes"]}
    assert {"Game", "Question", "User", "Admin"}.issubset(class_names)
    assert len(diagrams_by_name["SequenceDiagram1"]["entities"]["messages"]) >= 6
