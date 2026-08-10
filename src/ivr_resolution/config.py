from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_environment(path: Path | None = None) -> bool:
    """Load project settings from .env without replacing shell variables."""
    return load_dotenv(dotenv_path=path or PROJECT_ROOT / ".env", override=False)
