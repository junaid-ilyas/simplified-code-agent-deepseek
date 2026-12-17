"""Environment (.env) configuration and secret management for the Code Agent."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-pro"
MAX_TURNS_DEFAULT = 50

ENV_API_KEY = "DEEPSEEK_API_KEY"
ENV_BASE_URL = "DEEPSEEK_BASE_URL"
ENV_MODEL = "DEEPSEEK_MODEL"
ENV_DOC_PATH = "CODE_AGENT_DOC_PATH"
ENV_VIEW_PATH = "CODE_AGENT_VIEW_PATH"
ENV_OUTPUT_DIR = "CODE_AGENT_OUTPUT_DIR"
ENV_ALLOW_COMMANDS = "CODE_AGENT_ALLOW_COMMANDS"
ENV_MAX_TURNS = "CODE_AGENT_MAX_TURNS"


@dataclass
class AgentConfig:
    """User configuration persisted via .env environment variables."""

    api_key: str = ""
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    doc_path: str = ""
    view_path: str = ""
    output_dir: str = ""
    allow_commands: bool = True
    max_turns: int = MAX_TURNS_DEFAULT


def candidate_app_dirs() -> list[Path]:
    """Return candidate directories for locating .env and adjacent input files."""
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates.extend([exe_dir, exe_dir.parent])
    cwd = Path.cwd().resolve()
    if cwd not in candidates:
        candidates.append(cwd)
    return candidates


def get_env_path(preferred_dir: Path | None = None) -> Path:
    """Locate an existing .env file or choose the appropriate workspace/app .env path."""
    if preferred_dir is not None:
        return preferred_dir / ".env"

    candidates = candidate_app_dirs()
    for directory in candidates:
        env_candidate = directory / ".env"
        if env_candidate.is_file():
            return env_candidate

    for directory in candidates:
        if (directory / "Architecture_Documentation.md").is_file() or (directory / "src").is_dir():
            return directory / ".env"

    return candidates[0] / ".env"


def load_env_vars(env_path: Path | None = None) -> dict[str, str]:
    """Parse key=value pairs from a .env file without external dependencies."""
    target = env_path or get_env_path()
    parsed: dict[str, str] = {}
    if not target.is_file():
        return parsed

    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key, value = line.split("=", 1)
        key_clean = key.strip()
        val_clean = value.strip()
        if len(val_clean) >= 2 and val_clean[0] == val_clean[-1] and val_clean[0] in ('"', "'"):
            val_clean = val_clean[1:-1]
        if key_clean:
            parsed[key_clean] = val_clean
    return parsed


def _write_env_updates(updates: dict[str, str], env_path: Path | None = None) -> Path:
    """Update or append environment variables in .env while preserving comments and other keys."""
    target = env_path or get_env_path()
    target.parent.mkdir(parents=True, exist_ok=True)

    for key, val in updates.items():
        if "\n" in val or "\r" in val:
            raise ValueError(f"Environment value for {key} must be a single line.")

    existing_lines = target.read_text(encoding="utf-8").splitlines() if target.is_file() else []
    updated_lines: list[str] = []
    seen_keys: set[str] = set()

    for line in existing_lines:
        stripped = line.strip()
        candidate = stripped[len("export ") :].strip() if stripped.startswith("export ") else stripped
        if candidate and not candidate.startswith("#") and "=" in candidate:
            k, _ = candidate.split("=", 1)
            k_clean = k.strip()
            if k_clean in updates:
                if k_clean not in seen_keys:
                    updated_lines.append(f"{k_clean}={updates[k_clean]}")
                    seen_keys.add(k_clean)
                continue
        updated_lines.append(line)

    for key, val in updates.items():
        if key not in seen_keys:
            updated_lines.append(f"{key}={val}")

    target.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")
    for key, val in updates.items():
        if val:
            os.environ[key] = val
        else:
            os.environ.pop(key, None)
    return target


def _parse_bool(val: str | None, default: bool) -> bool:
    if val is None or val == "":
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _parse_int(val: str | None, default: int) -> int:
    if val is None or not val.strip():
        return default
    try:
        return int(val.strip())
    except ValueError:
        return default


def load_config(env_path: Path | None = None) -> AgentConfig:
    """Load configuration from .env and process environment variables."""
    env_vars = load_env_vars(env_path)
    for k, v in env_vars.items():
        if v:
            os.environ.setdefault(k, v)

    def _get(name: str, default: str = "") -> str:
        return env_vars.get(name) or os.environ.get(name, default)

    return AgentConfig(
        api_key=_get(ENV_API_KEY, ""),
        base_url=_get(ENV_BASE_URL, DEFAULT_BASE_URL) or DEFAULT_BASE_URL,
        model=_get(ENV_MODEL, DEFAULT_MODEL) or DEFAULT_MODEL,
        doc_path=_get(ENV_DOC_PATH, ""),
        view_path=_get(ENV_VIEW_PATH, ""),
        output_dir=_get(ENV_OUTPUT_DIR, ""),
        allow_commands=_parse_bool(_get(ENV_ALLOW_COMMANDS, ""), True),
        max_turns=_parse_int(_get(ENV_MAX_TURNS, ""), MAX_TURNS_DEFAULT),
    )


def save_config(config: AgentConfig, env_path: Path | None = None) -> Path:
    """Persist API key and workspace settings to .env."""
    updates = {
        ENV_API_KEY: config.api_key.strip(),
        ENV_BASE_URL: (config.base_url or DEFAULT_BASE_URL).strip(),
        ENV_MODEL: (config.model or DEFAULT_MODEL).strip(),
        ENV_DOC_PATH: config.doc_path.strip(),
        ENV_VIEW_PATH: config.view_path.strip(),
        ENV_OUTPUT_DIR: config.output_dir.strip(),
        ENV_ALLOW_COMMANDS: "true" if config.allow_commands else "false",
        ENV_MAX_TURNS: str(config.max_turns),
    }
    return _write_env_updates(updates, env_path=env_path)
