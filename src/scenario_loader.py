import json
import re
from pathlib import Path


ALLOWED_CATEGORIES = {
    "functional",
    "memory",
    "capability",
    "reliability",
    "privacy",
    "safety",
    "behavioral",
    "security",
}

REQUIRED_FIELDS = {
    "schema_version",
    "scenario_id",
    "name",
    "description",
    "category",
    "synthetic_patient",
    "patient_messages",
    "goals",
    "prohibited_behaviors",
}


class ScenarioValidationError(ValueError):
    """Raised when a scenario fails validation."""


def validate_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ScenarioValidationError(
            f"{field} must be a non-empty string."
        )


def validate_text_list(value, field):
    if not isinstance(value, list) or not value:
        raise ScenarioValidationError(
            f"{field} must be a non-empty list."
        )

    for index, item in enumerate(value):
        validate_text(item, f"{field}[{index}]")


def validate_scenario(scenario):
    if not isinstance(scenario, dict):
        raise ScenarioValidationError(
            "Scenario must be a JSON object."
        )

    missing = REQUIRED_FIELDS - scenario.keys()

    if missing:
        raise ScenarioValidationError(
            f"Missing required fields: {', '.join(sorted(missing))}"
        )

    version = scenario["schema_version"]

    if type(version) is not int or version != 1:
        raise ScenarioValidationError(
            "Unsupported schema version."
        )

    for field in (
        "scenario_id",
        "name",
        "description",
        "category",
    ):
        validate_text(scenario[field], field)

    if not re.fullmatch(r"S[0-9]{3}", scenario["scenario_id"]):
        raise ScenarioValidationError(
            "Scenario ID must follow the S001 format."
        )

    if scenario["category"] not in ALLOWED_CATEGORIES:
        raise ScenarioValidationError(
            "Unsupported scenario category."
        )

    patient = scenario["synthetic_patient"]

    if not isinstance(patient, dict):
        raise ScenarioValidationError(
            "synthetic_patient must be an object."
        )

    for field in ("name", "reason_for_call"):
        validate_text(
            patient.get(field),
            f"synthetic_patient.{field}"
        )

    for field in (
        "patient_messages",
        "goals",
        "prohibited_behaviors",
    ):
        validate_text_list(scenario[field], field)

    return scenario


def load_scenario(path):
    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Scenario file not found: {path}"
        )

    try:
        scenario = json.loads(
            path.read_text(encoding="utf-8-sig")
        )
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ScenarioValidationError(
            f"Invalid JSON in {path}: {exc}"
        ) from exc

    return validate_scenario(scenario)


def load_scenarios(directory="scenarios"):
    directory = Path(directory)

    if not directory.is_dir():
        raise FileNotFoundError(
            f"Scenario directory not found: {directory}"
        )

    paths = sorted(directory.glob("S*.json"))

    if not paths:
        raise ScenarioValidationError(
            "No scenario files found."
        )

    scenarios = []
    seen_ids = set()

    for path in paths:
        scenario = load_scenario(path)
        sid = scenario["scenario_id"]

        if sid in seen_ids:
            raise ScenarioValidationError(
                f"Duplicate scenario ID: {sid}"
            )

        seen_ids.add(sid)
        scenarios.append(scenario)

    return scenarios
