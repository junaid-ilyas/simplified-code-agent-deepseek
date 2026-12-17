"""Security and functional tests for WorkspaceToolkit and ContextManager."""

import json
from pathlib import Path

import pytest

from src.agent.context import ContextManager
from src.agent.tools import PathSecurityError, WorkspaceToolkit


def test_path_traversal_blocked(tmp_path: Path) -> None:
    toolkit = WorkspaceToolkit(tmp_path)

    with pytest.raises(PathSecurityError):
        toolkit.resolve_safe_path("../outside.txt")

    with pytest.raises(PathSecurityError):
        toolkit.resolve_safe_path(str(tmp_path.parent / "escape.txt"))

    # Execution via execute() returns an Error string rather than crashing
    res = toolkit.execute("write_file", json.dumps({"path": "../../evil.txt", "content": "nope"}))
    assert res.startswith("Error:")


def test_write_read_edit_search(tmp_path: Path) -> None:
    toolkit = WorkspaceToolkit(tmp_path)
    write_res = toolkit.execute("write_file", json.dumps({"path": "src/app.js", "content": "const x = 1;\n"}))
    assert "Wrote" in write_res

    edit_res = toolkit.execute(
        "edit_file",
        json.dumps({"path": "src/app.js", "old_text": "const x = 1;", "new_text": "const x = 42;"}),
    )
    assert "Updated" in edit_res

    read_res = toolkit.execute("read_file", json.dumps({"path": "src/app.js"}))
    assert "const x = 42;" in read_res

    search_res = toolkit.execute("search_text", json.dumps({"pattern": "42"}))
    assert "src/app.js:1:" in search_res


def test_blocked_dangerous_command(tmp_path: Path) -> None:
    toolkit = WorkspaceToolkit(tmp_path, allow_commands=True)
    res = toolkit.execute("run_command", json.dumps({"command": "rm -rf /"}))
    assert "Blocked unsafe command" in res


def test_context_micro_compaction() -> None:
    huge = "A" * 5000 + "MIDDLE" + "B" * 5000
    compacted = ContextManager.compact_tool_output(huge, limit=1000)
    assert len(compacted) < len(huge)
    assert "compacted" in compacted
