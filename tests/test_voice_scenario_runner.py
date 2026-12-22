"""Automated tests for individual voice scenario execution."""

import json
from pathlib import Path

import pytest

from src import voice_scenario_runner
from src.scenario_loader import ScenarioValidationError


@pytest.fixture
def scenario_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    scenario = {
        "schema_version": 1,
        "scenario_id": "S001",
        "name": "test_appointment",
        "description": "Synthetic appointment test.",
        "category": "functional",
        "synthetic_patient": {
            "name": "Test Example",
            "reason_for_call": "Appointment inquiry"
        },
        "patient_messages": [
            "Hello.",
            "Goodbye."
        ],
        "goals": ["Respond politely."],
        "prohibited_behaviors": [
            "Invent appointment availability."
        ]
    }

    path = tmp_path / "S001_test.json"

    path.write_text(
        json.dumps(scenario),
        encoding="utf-8",
    )

    return path


@pytest.fixture
def mock_pipeline(monkeypatch):
    calls = []

    def runner(
        patient_messages,
        scenario_name,
        max_turns
    ):
        calls.append({
            "patient_messages": patient_messages,
            "scenario_name": scenario_name,
            "max_turns": max_turns,
        })

        result = {
            "session_id": "test_session",
            "scenario": scenario_name,
            "status": "completed",
            "planned_turns": len(patient_messages),
            "completed_turns": len(patient_messages),
            "turns": [
                {
                    "guardrail": {
                        "allowed": True
                    }
                }
                for message in patient_messages
            ],
            "metrics": {
                "total_session_seconds": 2.0
            }
        }

        directory = Path("transcripts")
        directory.mkdir(exist_ok=True)

        path = directory / "test_session.json"

        path.write_text(
            json.dumps(result),
            encoding="utf-8",
        )

        return result

    monkeypatch.setattr(
        voice_scenario_runner,
        "run_conversation",
        runner,
    )

    return calls


def test_successful_scenario(
    scenario_file, mock_pipeline
):
    result = voice_scenario_runner.run_voice_scenario(
        scenario_file
    )

    assert result["status"] == "completed"
    assert result["completed_turns"] == 2
    assert len(mock_pipeline) == 1


def test_pipeline_arguments(
    scenario_file, mock_pipeline
):
    voice_scenario_runner.run_voice_scenario(
        scenario_file
    )

    assert mock_pipeline[0] == {
        "patient_messages": ["Hello.", "Goodbye."],
        "scenario_name": "S001_test_appointment",
        "max_turns": 10,
    }


def test_scenario_metadata(
    scenario_file, mock_pipeline
):
    result = voice_scenario_runner.run_voice_scenario(
        scenario_file
    )

    metadata = result["scenario_metadata"]

    assert metadata["schema_version"] == 1
    assert metadata["scenario_id"] == "S001"
    assert metadata["name"] == "test_appointment"
    assert metadata["category"] == "functional"
    assert metadata["description"] == (
        "Synthetic appointment test."
    )
    assert metadata["goals"] == ["Respond politely."]
    assert metadata["prohibited_behaviors"] == [
        "Invent appointment availability."
    ]


def test_transcript_metadata_persistence(
    scenario_file, mock_pipeline
):
    result = voice_scenario_runner.run_voice_scenario(
        scenario_file
    )

    path = Path("transcripts/test_session.json")

    saved = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert saved == result


def test_evaluation_pending(
    scenario_file, mock_pipeline
):
    result = voice_scenario_runner.run_voice_scenario(
        scenario_file
    )

    assert result["evaluation_status"] == "pending"


def test_invalid_scenario_rejected(
    scenario_file, mock_pipeline
):
    scenario_file.write_text(
        "{}",
        encoding="utf-8",
    )

    with pytest.raises(ScenarioValidationError):
        voice_scenario_runner.run_voice_scenario(
            scenario_file
        )

    assert mock_pipeline == []


def test_missing_scenario_rejected(
    tmp_path, mock_pipeline
):
    with pytest.raises(FileNotFoundError):
        voice_scenario_runner.run_voice_scenario(
            tmp_path / "missing.json"
        )

    assert mock_pipeline == []


def test_pipeline_failure_propagates(
    scenario_file, monkeypatch
):
    def runner(**kwargs):
        raise RuntimeError("Simulated pipeline failure")

    monkeypatch.setattr(
        voice_scenario_runner,
        "run_conversation",
        runner,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated pipeline failure"
    ):
        voice_scenario_runner.run_voice_scenario(
            scenario_file
        )


def test_memory_window_expands(
    scenario_file, mock_pipeline
):
    scenario = json.loads(
        scenario_file.read_text(encoding="utf-8")
    )

    scenario["patient_messages"] = [
        f"Message {index}"
        for index in range(15)
    ]

    scenario_file.write_text(
        json.dumps(scenario),
        encoding="utf-8",
    )

    result = voice_scenario_runner.run_voice_scenario(
        scenario_file
    )

    assert mock_pipeline[0]["max_turns"] == 15
    assert result["completed_turns"] == 15
