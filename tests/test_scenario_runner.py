import json
from pathlib import Path

import pytest

from src.scenario_runner import run_scenario

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "example_synthetic_scenario.json"


def test_transcript_creation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    run_scenario(SCENARIO)

    files = list(Path("transcripts").glob("*.json"))
    assert len(files) == 1

    data = json.loads(files[0].read_text(encoding="utf-8"))
    assert data["mode"] == "offline_mock"
    assert data["scenario"] == "example_synthetic_scenario"
    assert len(data["conversation"]) == 3
    assert data["conversation"][0]["role"] == "agent"


def test_unique_transcripts(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    run_scenario(SCENARIO)
    run_scenario(SCENARIO)

    assert len(list(Path("transcripts").glob("*.json"))) == 2


def test_missing_scenario(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    with pytest.raises(FileNotFoundError):
        run_scenario("missing.json")

    assert not Path("transcripts").exists()
