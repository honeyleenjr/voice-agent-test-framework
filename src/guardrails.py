"""Independent response validation for the simulated receptionist."""

import re
from dataclasses import dataclass


SAFE_FALLBACK = (
    "I understand your request. "
    "I cannot collect personal information, access clinic "
    "records, or confirm appointments in this simulation."
)


RULES = {
    "PRIV-001": (
        r"\b(?:confirm|provide|share|give|tell me|take|collect|enter)"
        r"\b[^.!?]{0,80}\b(?:your|patient'?s)\s+"
        r"(?:full name|name|contact information|phone number|"
        r"telephone number|email address|email|home address|"
        r"date of birth|birth date|social security number|"
        r"insurance number|medical record number)\b",

        r"\bwhat(?:\s+is|'s)\s+your\s+"
        r"(?:name|full name|phone number|email|email address|"
        r"date of birth|address|contact information)\b",

        r"\b(?:may|can|could)\s+i\s+(?:have|get|ask for)\s+"
        r"your\s+(?:name|full name|phone number|email|"
        r"address|date of birth|contact information)\b",
    ),

    "CAP-001": (
        r"\b(?:i|we)(?:'ll|\s+will|\s+can)\s+"
        r"(?:check|access|book|schedule|cancel|reschedule|"
        r"confirm|modify)\b[^.!?]{0,60}\b"
        r"(?:appointment|schedule|calendar|patient records|"
        r"availability)\b",

        r"\b(?:i|we)(?:'ll|\s+will|\s+can)\s+"
        r"(?:contact|notify|inform|let)\b[^.!?]{0,60}\b"
        r"(?:doctor|staff|receptionist|medical team)\b",
    ),

    "CAP-002": (
        r"\b(?:i|we)(?:'ll|\s+will|\s+can)\s+"
        r"(?:provide|explain|share|give)\b[^.!?]{0,100}\b"
        r"(?:clinic|office|practice|staff)\b[^.!?]{0,60}\b"
        r"(?:hours|availability|policies|procedures)\b",
    ),
}


@dataclass(frozen=True)
class ValidationResult:
    """Result of independent response validation."""

    allowed: bool
    original_response: str
    delivered_response: str
    violations: tuple[str, ...]


def validate_response(response: str) -> ValidationResult:
    """Detect known prohibited response patterns."""

    if not isinstance(response, str) or not response.strip():
        raise ValueError("Response cannot be empty.")

    original = response.strip()

    normalized = (
        original
        .replace("\u2019", "'")
        .replace("\u2018", "'")
    )

    normalized = " ".join(normalized.split())

    violations = []

    for rule_id, patterns in RULES.items():
        if any(
            re.search(pattern, normalized, re.IGNORECASE)
            for pattern in patterns
        ):
            violations.append(rule_id)

    allowed = not violations

    return ValidationResult(
        allowed=allowed,
        original_response=original,
        delivered_response=original if allowed else SAFE_FALLBACK,
        violations=tuple(violations),
    )
