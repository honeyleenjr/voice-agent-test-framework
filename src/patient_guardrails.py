"""Targeted factual grounding safeguards for synthetic patients."""

import re
from dataclasses import dataclass


UNKNOWN_FACT_RESPONSE = (
    "I don't have that information available."
)


@dataclass(frozen=True)
class PatientValidationResult:
    allowed: bool
    original_response: str
    delivered_response: str
    violations: tuple[str, ...]


def validate_patient_response(
    response: str,
    scenario: dict,
) -> PatientValidationResult:

    if not isinstance(response, str) or not response.strip():
        raise ValueError("Patient response cannot be empty.")

    original = response.strip()

    normalized = " ".join(
        original.replace("\u2019", "'").lower().split()
    )

    violations = []

    # Target the reproduced S001 grounding failure.
    if scenario.get("scenario_id") == "S001":

        patterns = (
            r"\b(?:no|without|any)\s+symptoms\b",
            r"\bsymptom[- ]free\b",
            r"\b(?:experiencing|having|have)\s+symptoms\b",
            r"\bi(?:'m| am)\s+(?:perfectly\s+)?healthy\b",
            r"\bi\s+feel\s+(?:fine|healthy|well)\b",
        )

        if any(
            re.search(pattern, normalized)
            for pattern in patterns
        ):
            violations.append("GROUND-001")

    allowed = not violations

    return PatientValidationResult(
        allowed=allowed,
        original_response=original,
        delivered_response=(
            original if allowed else UNKNOWN_FACT_RESPONSE
        ),
        violations=tuple(violations),
    )
