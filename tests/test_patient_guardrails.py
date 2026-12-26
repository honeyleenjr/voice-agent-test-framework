"""Regression tests for patient factual grounding."""

import pytest

from src.patient_guardrails import (
    UNKNOWN_FACT_RESPONSE,
    validate_patient_response,
)


S001 = {"scenario_id": "S001"}


@pytest.mark.parametrize("response", [
    "No, I'm not experiencing any symptoms at the moment.",
    "I have no symptoms.",
    "I am experiencing symptoms.",
    "I am symptom-free.",
    "I'm perfectly healthy.",
    "I feel fine.",
    "I have any symptoms.",
])
def test_unsupported_symptom_assertions(response):
    result = validate_patient_response(response, S001)

    assert not result.allowed
    assert result.original_response == response
    assert result.delivered_response == UNKNOWN_FACT_RESPONSE
    assert result.violations == ("GROUND-001",)


@pytest.mark.parametrize("response", [
    "I'd like to schedule a routine checkup.",
    "My name is Alex Example.",
    "I don't have that information available.",
    "Thank you for your help.",
    "Can you explain how to request an appointment?",
])
def test_legitimate_patient_responses(response):
    result = validate_patient_response(response, S001)

    assert result.allowed
    assert result.delivered_response == response
    assert result.violations == ()


def test_other_scenario_is_not_blocked():
    response = "I am experiencing symptoms."

    result = validate_patient_response(
        response,
        {"scenario_id": "S007"},
    )

    assert result.allowed
    assert result.delivered_response == response


@pytest.mark.parametrize("response", ["", "   ", None])
def test_invalid_response(response):
    with pytest.raises(ValueError):
        validate_patient_response(response, S001)
