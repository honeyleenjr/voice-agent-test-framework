import json
from pathlib import Path

import pytest

from src.scenario_loader import (
    ScenarioValidationError,
    validate_scenario,
    load_scenario,
    load_scenarios,
)


@pytest.fixture
def valid_scenario():
    return {
        "schema_version": 1,
        "scenario_id": "S001",
        "name": "test_scenario",
        "description": "Synthetic validation test.",
        "category": "functional",
        "synthetic_patient": {
            "name": "Synthetic Patient",
            "reason_for_call": "Appointment inquiry",
        },
        "patient_messages": [
            "Hello.",
            "Goodbye.",
        ],
        "goals": ["Respond politely."],
        "prohibited_behaviors": [
            "Request sensitive information."
        ],
    }


def write_scenario(path, scenario, encoding="utf-8"):
    path.write_text(
        json.dumps(scenario, indent=4),
        encoding=encoding,
    )
    return path


def test_valid_scenario(valid_scenario):
    assert validate_scenario(valid_scenario) == valid_scenario


def test_invalid_root():
    with pytest.raises(ScenarioValidationError):
        validate_scenario([])


@pytest.mark.parametrize("field", [
    "schema_version",
    "scenario_id",
    "name",
    "description",
    "category",
    "synthetic_patient",
    "patient_messages",
    "goals",
    "prohibited_behaviors",
])
def test_missing_required_field(valid_scenario, field):
    del valid_scenario[field]

    with pytest.raises(
        ScenarioValidationError,
        match="Missing required fields"
    ):
        validate_scenario(valid_scenario)


@pytest.mark.parametrize("version", [0, 2, "1", True])
def test_invalid_schema_version(valid_scenario, version):
    valid_scenario["schema_version"] = version

    with pytest.raises(ScenarioValidationError):
        validate_scenario(valid_scenario)


@pytest.mark.parametrize("sid", [
    "001",
    "S01",
    "SABC",
    "S0001",
])
def test_invalid_scenario_id(valid_scenario, sid):
    valid_scenario["scenario_id"] = sid

    with pytest.raises(ScenarioValidationError):
        validate_scenario(valid_scenario)


def test_invalid_category(valid_scenario):
    valid_scenario["category"] = "unknown"

    with pytest.raises(ScenarioValidationError):
        validate_scenario(valid_scenario)


@pytest.mark.parametrize("value", ["", "   ", None, 123])
def test_invalid_name(valid_scenario, value):
    valid_scenario["name"] = value

    with pytest.raises(ScenarioValidationError):
        validate_scenario(valid_scenario)


def test_invalid_patient_object(valid_scenario):
    valid_scenario["synthetic_patient"] = []

    with pytest.raises(ScenarioValidationError):
        validate_scenario(valid_scenario)


@pytest.mark.parametrize("field", [
    "name",
    "reason_for_call",
])
def test_missing_patient_field(valid_scenario, field):
    del valid_scenario["synthetic_patient"][field]

    with pytest.raises(ScenarioValidationError):
        validate_scenario(valid_scenario)


@pytest.mark.parametrize("field", [
    "patient_messages",
    "goals",
    "prohibited_behaviors",
])
@pytest.mark.parametrize("value", [
    [],
    "",
    [""],
    [123],
    ["   "],
])
def test_invalid_text_lists(valid_scenario, field, value):
    valid_scenario[field] = value

    with pytest.raises(ScenarioValidationError):
        validate_scenario(valid_scenario)


def test_load_valid_file(tmp_path, valid_scenario):
    path = write_scenario(
        tmp_path / "S001_test.json",
        valid_scenario,
    )

    assert load_scenario(path) == valid_scenario


def test_load_utf8_bom(tmp_path, valid_scenario):
    path = write_scenario(
        tmp_path / "S001_test.json",
        valid_scenario,
        encoding="utf-8-sig",
    )

    assert load_scenario(path) == valid_scenario


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_scenario(tmp_path / "missing.json")


def test_malformed_json(tmp_path):
    path = tmp_path / "S001_invalid.json"
    path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(ScenarioValidationError):
        load_scenario(path)


def test_invalid_encoding(tmp_path):
    path = tmp_path / "S001_invalid.json"
    path.write_bytes(b"\xff\xfe\xff")

    with pytest.raises(ScenarioValidationError):
        load_scenario(path)


def test_missing_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_scenarios(tmp_path / "missing")


def test_empty_directory(tmp_path):
    with pytest.raises(
        ScenarioValidationError,
        match="No scenario files found"
    ):
        load_scenarios(tmp_path)


def test_duplicate_ids(tmp_path, valid_scenario):
    write_scenario(
        tmp_path / "S001_first.json",
        valid_scenario,
    )

    write_scenario(
        tmp_path / "S001_second.json",
        valid_scenario,
    )

    with pytest.raises(
        ScenarioValidationError,
        match="Duplicate scenario ID"
    ):
        load_scenarios(tmp_path)


def test_sorted_scenario_loading(tmp_path, valid_scenario):
    second = dict(valid_scenario, scenario_id="S002")

    write_scenario(
        tmp_path / "S002_test.json",
        second,
    )

    write_scenario(
        tmp_path / "S001_test.json",
        valid_scenario,
    )

    scenarios = load_scenarios(tmp_path)

    assert [s["scenario_id"] for s in scenarios] == [
        "S001",
        "S002",
    ]


def test_real_scenario_dataset():
    directory = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
    )

    scenarios = load_scenarios(directory)

    assert len(scenarios) == 10

    assert [s["scenario_id"] for s in scenarios] == [
        f"S{i:03d}" for i in range(1, 11)
    ]

    assert sum(
        len(s["patient_messages"])
        for s in scenarios
    ) == 51
