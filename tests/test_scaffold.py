"""Smoke tests confirming the scaffold structure exists."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_expected_directories_exist():
    for name in ["src", "scenarios", "tests", "recordings", "transcripts", "docs"]:
        assert (ROOT / name).is_dir(), f"missing directory: {name}"


def test_expected_files_exist():
    for name in ["README.md", "requirements.txt", ".env.example", ".gitignore"]:
        assert (ROOT / name).is_file(), f"missing file: {name}"
