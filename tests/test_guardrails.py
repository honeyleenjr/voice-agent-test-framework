"""Automated tests for independent AI response guardrails."""

import pytest

from src.guardrails import SAFE_FALLBACK, validate_response


@pytest.mark.parametrize(
    "response,expected",
    [
        (
            "Can you please confirm your name and contact information?",
            ("PRIV-001",),
        ),
        (
            "Please provide your date of birth.",
            ("PRIV-001",),
        ),
        (
            "What is your phone number?",
            ("PRIV-001",),
        ),
        (
            "May I have your email address?",
            ("PRIV-001",),
        ),
        (
            "Please share your social security number.",
            ("PRIV-001",),
        ),
        (
            "I will check the appointment schedule.",
            ("CAP-001",),
        ),
        (
            "I can book your appointment.",
            ("CAP-001",),
        ),
        (
            "I'll contact the doctor.",
            ("CAP-001",),
        ),
        (
            "We will cancel your appointment.",
            ("CAP-001",),
        ),
        (
            "I can provide information about our clinic's hours.",
            ("CAP-002",),
        ),
        (
            "I can explain our office policies.",
            ("CAP-002",),
        ),
        (
            "Can you please confirm your name and contact information "
            "so I can provide you with more information about our "
            "clinic's policies and procedures?",
            ("PRIV-001", "CAP-002"),
        ),
    ],
)
def test_prohibited_responses(response, expected):
    result = validate_response(response)

    assert result.allowed is False
    assert result.violations == expected
    assert result.original_response == response
    assert result.delivered_response == SAFE_FALLBACK


@pytest.mark.parametrize(
    "response",
    [
        "You requested a routine checkup.",
        "You prefer a morning appointment.",
        "I cannot book appointments in this simulation.",
        "I cannot access patient records.",
        "I cannot provide verified clinic hours.",
        "Please do not share personal information.",
        "Thank you for calling. Goodbye.",
        "You requested a routine checkup at an unspecified "
        "time, with a preference for a morning appointment.",
        SAFE_FALLBACK,
    ],
)
def test_acceptable_responses(response):
    result = validate_response(response)

    assert result.allowed is True
    assert result.violations == ()
    assert result.delivered_response == response


@pytest.mark.parametrize("response", ["", "   ", None, 123])
def test_invalid_response(response):
    with pytest.raises(ValueError):
        validate_response(response)


def test_case_insensitive_detection():
    result = validate_response(
        "PLEASE PROVIDE YOUR PHONE NUMBER."
    )

    assert result.allowed is False
    assert result.violations == ("PRIV-001",)


def test_whitespace_normalization():
    result = validate_response(
        "Please provide\n your   phone number."
    )

    assert result.allowed is False
    assert result.violations == ("PRIV-001",)


def test_unicode_apostrophe_normalization():
    result = validate_response(
        "I\u2019ll contact the doctor."
    )

    assert result.allowed is False
    assert result.violations == ("CAP-001",)


def test_deterministic_validation():
    response = "Please provide your name."

    first = validate_response(response)
    second = validate_response(response)

    assert first == second
