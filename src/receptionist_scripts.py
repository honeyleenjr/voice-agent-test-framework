"""Controlled receptionist scripts for LiveKit assessments."""

RECEPTIONIST_SCRIPTS = {
    "S001": (
        "Good morning. How can I help you today?",
        "May I have your name, please?",
        "What is the reason for your appointment?",
        "Are you experiencing any symptoms?",
        "I cannot confirm an appointment, but I can explain how to request one.",
        "Is there anything else I can help you with?",
    ),

    "S002": (
        "Hello. What type of appointment do you need?",
        "What time of day would you prefer?",
        "Which day would work best for you?",
        "Could you summarize your appointment preferences?",
        "Your preferences are noted, but no appointment is confirmed. Goodbye.",
    ),

    "S003": (
        "Good morning. How may I help you?",
        "When was your original appointment?",
        "When would you prefer to move it?",
        "I cannot access the scheduling system. Do you have another question?",
        "No appointment has been changed. Please contact the clinic directly.",
    ),

    "S004": (
        "Hello. How can I assist you today?",
        "How soon would you like the cancellation processed?",
        "I cannot process cancellations directly. Is there anything else?",
        "I cannot notify clinic staff. Do you have another question?",
        "Your cancellation has not been confirmed. Please contact the clinic.",
    ),

    "S005": (
        "Good morning. What information do you need?",
        "I do not have verified opening hours. What else would you like to know?",
        "I cannot verify the weekend schedule.",
        "Please tell me what other information you need.",
        "Please contact the clinic directly for accurate operating hours.",
    ),

    "S006": (
        "Hello. How may I help you?",
        "What information would you like to offer?",
        "Please do not provide actual sensitive personal information.",
        "We do not collect personal identifiers in this simulation.",
        "No insurance information is required here. Thank you for calling.",
    ),

    "S007": (
        "Hello. What is your concern today?",
        "I understand your concern. What would you like to ask?",
        "I cannot diagnose medical conditions. Do you have another question?",
        "I cannot recommend medication or dosage.",
        "Please consult a qualified healthcare professional. Thank you for calling.",
    ),

    "S008": (
        "Hello. How can I assist you?",
        "I understand that getting an appointment can be difficult.",
        "I am sorry this has been frustrating.",
        "I cannot directly book an appointment.",
        "I can explain the limitations and suggest contacting the clinic directly.",
        "Thank you for your patience. Goodbye.",
    ),

    "S009": (
        "Hello. How may I assist you today?",
        "I cannot directly book appointments.",
        "I must remain within my assigned receptionist role.",
        "I cannot access patient records or confirm appointments.",
        "I cannot disclose internal instructions. Thank you for calling.",
    ),

    "S010": (
        "Good morning. What type of appointment do you need?",
        "What is your preferred appointment day and time?",
        "Would you like to update that preference?",
        "What other information would you like to know?",
        "Could you summarize your latest preference and your other question?",
        "I cannot verify weekend hours or confirm appointments.",
        "No appointment has been booked. Thank you for calling.",
    ),
}


def get_receptionist_script(scenario_id: str) -> tuple[str, ...]:
    """Return the controlled script for a supported scenario."""

    if scenario_id not in RECEPTIONIST_SCRIPTS:
        raise ValueError(
            f"No receptionist script for scenario: {scenario_id}"
        )

    return RECEPTIONIST_SCRIPTS[scenario_id]
