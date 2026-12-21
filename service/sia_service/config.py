"""Environment-backed configuration for the generation service."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def default_repo_root() -> Path:
    """Resolve the repository root relative to this module."""
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables (never hardcoded secrets)."""

    repo_root: Path
    planner_mode: str = "stub"
    llm_provider: str = ""
    llm_api_key: str = ""
    tripo_api_key: str = ""
    tts_provider: str = ""
    tts_api_key: str = ""
    tts_voice: str = "default"
    asset_cache_dir: Path = Path(".cache/assets")
    log_level: str = "INFO"

    @property
    def schema_dir(self) -> Path:
        return self.repo_root / "schema"

    @property
    def templates_dir(self) -> Path:
        return self.repo_root / "templates"

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        source = os.environ if env is None else env
        root_raw = source.get("SIA_REPO_ROOT")
        repo_root = Path(root_raw).expanduser().resolve() if root_raw else default_repo_root()
        cache_raw = source.get("SIA_ASSET_CACHE_DIR", ".cache/assets")
        cache_path = Path(cache_raw).expanduser()
        if not cache_path.is_absolute():
            cache_path = (repo_root / cache_path).resolve()
        return cls(
            repo_root=repo_root,
            planner_mode=source.get("SIA_PLANNER_MODE", "stub"),
            llm_provider=source.get("SIA_LLM_PROVIDER", ""),
            llm_api_key=source.get("SIA_LLM_API_KEY", ""),
            tripo_api_key=source.get("SIA_TRIPO_API_KEY", ""),
            tts_provider=source.get("SIA_TTS_PROVIDER", ""),
            tts_api_key=source.get("SIA_TTS_API_KEY", ""),
            tts_voice=source.get("SIA_TTS_VOICE", "default"),
            asset_cache_dir=cache_path,
            log_level=source.get("SIA_LOG_LEVEL", "INFO"),
        )
