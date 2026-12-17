"""Tests for .env-based configuration and DEEPSEEK_API_KEY persistence."""

import os
from pathlib import Path

from src.config import AgentConfig, load_config, save_config


def test_all_config_saved_and_loaded_via_env(tmp_path: Path, monkeypatch) -> None:
    for key in (
        "DEEPSEEK_API_KEY",
        "DEEPSEEK_BASE_URL",
        "DEEPSEEK_MODEL",
        "CODE_AGENT_DOC_PATH",
        "CODE_AGENT_VIEW_PATH",
        "CODE_AGENT_OUTPUT_DIR",
        "CODE_AGENT_ALLOW_COMMANDS",
        "CODE_AGENT_MAX_TURNS",
    ):
        monkeypatch.delenv(key, raising=False)

    env_path = tmp_path / ".env"
    env_path.write_text("# Existing comment\nOTHER_VAR=keep_me\n", encoding="utf-8")

    cfg = AgentConfig(
        api_key="sk-test-secret-123",
        output_dir=str(tmp_path / "out"),
        allow_commands=False,
    )
    saved_env_path = save_config(cfg, env_path=env_path)

    assert saved_env_path == env_path
    assert not (tmp_path / "config.json").exists()

    env_text = env_path.read_text(encoding="utf-8")
    assert "# Existing comment" in env_text
    assert "OTHER_VAR=keep_me" in env_text
    assert "DEEPSEEK_API_KEY=sk-test-secret-123" in env_text
    assert "CODE_AGENT_ALLOW_COMMANDS=false" in env_text

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    loaded = load_config(env_path=env_path)
    assert loaded.api_key == "sk-test-secret-123"
    assert loaded.output_dir == str(tmp_path / "out")
    assert loaded.allow_commands is False
    assert os.environ.get("DEEPSEEK_API_KEY") == "sk-test-secret-123"
