"""Centralized configuration for the voice agent framework."""

import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(
    dotenv_path=PROJECT_ROOT / ".env",
    override=False
)


def get_setting(name: str, default: str = "") -> str:
    """Read an environment setting with a fallback value."""
    return os.environ.get(name, default)
