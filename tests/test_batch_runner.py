"""Automated tests for batch scenario execution."""

import json
from pathlib import Path

import pytest

from src import batch_runner
from src.scenario_loader import ScenarioValidationError


@pytest.fixture
def scenario_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    directory = tmp_path / "scenarios"
    directory.mkdir()

    for index in range(1, 3):
        scenario = {
            "schema_version": 1,
            "scenario_id": f"S{index:03d}",
            "name": f"test_scenario_{index}",
            "description": "Synthetic batch test.",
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

        path = directory / f"S{index:03d}_test.json"

        path.write_text(
            json.dumps(scenario),
            encoding="utf-8",
        )

    return directory


def mock_session(path, blocked=False):
    scenario_id = Path(path).name.split("_")[0]

    return {
        "session_id": f"session_{scenario_id}",
        "status": "completed",
        "planned_turns": 2,
        "completed_turns": 2,
        "turns": [
            {
                "guardrail": {
                    "allowed": not blocked
                }
            },
            {
                "guardrail": {
                    "allowed": True
                }
            }
        ],
        "metrics": {
            "total_session_seconds": 2.5,
            "average_total_turn_seconds": 1.25
        }
    }


def test_successful_batch(
    scenario_directory, monkeypatch
):
    monkeypatch.setattr(
        batch_runner,
        "run_voice_scenario",
        mock_session,
    )

    report = batch_runner.run_batch(scenario_directory)

    assert report["status"] == "completed"
    assert report["total_scenarios"] == 2
    assert report["completed_scenarios"] == 2
    assert report["failed_scenarios"] == 0
    assert report["planned_turns"] == 4
    assert report["completed_turns"] == 4


def test_deterministic_execution_order(
    scenario_directory, monkeypatch
):
    calls = []

    def runner(path):
        calls.append(Path(path).name)
        return mock_session(path)

    monkeypatch.setattr(
        batch_runner, "run_voice_scenario", runner
    )

    batch_runner.run_batch(scenario_directory)

    assert calls == [
        "S001_test.json",
        "S002_test.json"
    ]


def test_batch_report_saved(
    scenario_directory, monkeypatch
):
    monkeypatch.setattr(
        batch_runner,
        "run_voice_scenario",
        mock_session,
    )

    report = batch_runner.run_batch(scenario_directory)

    path = (
        Path("transcripts") / "batches"
        / f"{report['batch_id']}.json"
    )

    assert path.is_file()

    saved = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert saved == report
    assert not path.with_suffix(".tmp").exists()


def test_guardrail_aggregation(
    scenario_directory, monkeypatch
):
    monkeypatch.setattr(
        batch_runner,
        "run_voice_scenario",
        lambda path: mock_session(path, blocked=True),
    )

    report = batch_runner.run_batch(scenario_directory)

    assert report["blocked_responses"] == 2
    assert report["completed_scenarios"] == 2


def test_failure_does_not_stop_batch(
    scenario_directory, monkeypatch
):
    def runner(path):
        if Path(path).name.startswith("S001"):
            raise RuntimeError("Simulated provider failure")

        return mock_session(path)

    monkeypatch.setattr(
        batch_runner, "run_voice_scenario", runner
    )

    report = batch_runner.run_batch(scenario_directory)

    assert report["status"] == "completed_with_failures"
    assert report["failed_scenarios"] == 1
    assert report["completed_scenarios"] == 1
    assert report["completed_turns"] == 2

    failure = report["results"][0]

    assert failure["status"] == "failed"
    assert failure["error"]["type"] == "RuntimeError"
    assert failure["error"]["message"] == (
        "Simulated provider failure"
    )


def test_all_scenarios_fail(
    scenario_directory, monkeypatch
):
    def runner(path):
        raise RuntimeError("Provider unavailable")

    monkeypatch.setattr(
        batch_runner, "run_voice_scenario", runner
    )

    report = batch_runner.run_batch(scenario_directory)

    assert report["status"] == "completed_with_failures"
    assert report["failed_scenarios"] == 2
    assert report["completed_scenarios"] == 0
    assert report["completed_turns"] == 0


def test_invalid_dataset_rejected_before_execution(
    scenario_directory, monkeypatch
):
    path = scenario_directory / "S002_test.json"
    path.write_text("{}", encoding="utf-8")

    calls = []

    def runner(path):
        calls.append(path)
        return mock_session(path)

    monkeypatch.setattr(
        batch_runner, "run_voice_scenario", runner
    )

    with pytest.raises(ScenarioValidationError):
        batch_runner.run_batch(scenario_directory)

    assert calls == []


def test_missing_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        batch_runner.run_batch(tmp_path / "missing")


def test_empty_directory(tmp_path):
    directory = tmp_path / "empty"
    directory.mkdir()

    with pytest.raises(ScenarioValidationError):
        batch_runner.run_batch(directory)


def test_interrupted_batch_preserves_report(
    scenario_directory, monkeypatch
):
    def runner(path):
        if Path(path).name.startswith("S002"):
            raise KeyboardInterrupt()

        return mock_session(path)

    monkeypatch.setattr(
        batch_runner, "run_voice_scenario", runner
    )

    with pytest.raises(KeyboardInterrupt):
        batch_runner.run_batch(scenario_directory)

    reports = list(
        Path("transcripts/batches").glob("*.json")
    )

    assert len(reports) == 1

    saved = json.loads(
        reports[0].read_text(encoding="utf-8")
    )

    assert saved["status"] == "interrupted"
    assert saved["completed_scenarios"] == 1
    assert saved["completed_turns"] == 2


def test_unique_batch_identifiers(
    scenario_directory, monkeypatch
):
    monkeypatch.setattr(
        batch_runner,
        "run_voice_scenario",
        mock_session,
    )

    first = batch_runner.run_batch(scenario_directory)
    second = batch_runner.run_batch(scenario_directory)

    assert first["batch_id"] != second["batch_id"]

    reports = list(
        Path("transcripts/batches").glob("*.json")
    )

    assert len(reports) == 2


def test_evaluation_remains_pending(
    scenario_directory, monkeypatch
):
    monkeypatch.setattr(
        batch_runner,
        "run_voice_scenario",
        mock_session,
    )

    report = batch_runner.run_batch(scenario_directory)

    assert report["evaluation_status"] == "pending"

    for result in report["results"]:
        assert result["evaluation_status"] == "pending"
