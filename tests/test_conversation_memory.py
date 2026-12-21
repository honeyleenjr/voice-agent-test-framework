"""Automated tests for session-based conversation memory."""

import pytest

from src.conversation_memory import ConversationMemory


SYSTEM_PROMPT = "You are a simulated receptionist."


def test_initial_memory():
    memory = ConversationMemory(SYSTEM_PROMPT)

    assert memory.message_count == 0
    assert memory.get_messages() == [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]


def test_message_accumulation():
    memory = ConversationMemory(SYSTEM_PROMPT)

    memory.add_user("I need a checkup.")
    memory.add_assistant("Morning or afternoon?")
    memory.add_user("Morning, please.")
    memory.add_assistant("Understood.")

    assert memory.message_count == 4
    assert len(memory.get_messages()) == 5


def test_message_order():
    memory = ConversationMemory(SYSTEM_PROMPT)

    memory.add_user("Hello.")
    memory.add_assistant("How can I help?")

    messages = memory.get_messages()

    assert messages[1] == {
        "role": "user",
        "content": "Hello."
    }

    assert messages[2] == {
        "role": "assistant",
        "content": "How can I help?"
    }


def test_empty_system_prompt():
    with pytest.raises(ValueError, match="System prompt"):
        ConversationMemory("   ")


@pytest.mark.parametrize("limit", [0, -1, 1.5, True])
def test_invalid_history_limit(limit):
    with pytest.raises(ValueError, match="Max turns"):
        ConversationMemory(SYSTEM_PROMPT, max_turns=limit)


def test_empty_message():
    memory = ConversationMemory(SYSTEM_PROMPT)

    with pytest.raises(ValueError, match="Message content"):
        memory.add_user("   ")


def test_invalid_role_sequence():
    memory = ConversationMemory(SYSTEM_PROMPT)

    with pytest.raises(ValueError, match="Expected user"):
        memory.add_assistant("Hello.")

    memory.add_user("Hello.")

    with pytest.raises(ValueError, match="Expected assistant"):
        memory.add_user("Another message.")

    assert memory.message_count == 1


def test_sliding_window():
    memory = ConversationMemory(SYSTEM_PROMPT, max_turns=2)

    for turn in range(1, 4):
        memory.add_user(f"Question {turn}")
        memory.add_assistant(f"Answer {turn}")

    messages = memory.get_messages()

    assert memory.message_count == 4
    assert messages[0]["content"] == SYSTEM_PROMPT
    assert messages[1]["content"] == "Question 2"
    assert messages[2]["content"] == "Answer 2"
    assert messages[3]["content"] == "Question 3"
    assert messages[4]["content"] == "Answer 3"


def test_pending_user_message():
    memory = ConversationMemory(SYSTEM_PROMPT, max_turns=1)

    memory.add_user("First question.")
    memory.add_assistant("First answer.")
    memory.add_user("Second question.")

    messages = memory.get_messages()

    assert memory.message_count == 1
    assert messages[0]["role"] == "system"
    assert messages[1]["content"] == "Second question."

    memory.add_assistant("Second answer.")

    assert memory.message_count == 2


def test_memory_reset():
    memory = ConversationMemory(SYSTEM_PROMPT)

    memory.add_user("Hello.")
    memory.add_assistant("Welcome.")
    memory.reset()

    assert memory.message_count == 0
    assert memory.get_messages() == [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]


def test_session_isolation():
    first = ConversationMemory("Patient instructions.")
    second = ConversationMemory("Receptionist instructions.")

    first.add_user("First session message.")

    assert first.message_count == 1
    assert second.message_count == 0
    assert second.get_messages()[0]["content"] == (
        "Receptionist instructions."
    )


def test_snapshot_protection():
    memory = ConversationMemory(SYSTEM_PROMPT)
    memory.add_user("Original message.")

    snapshot = memory.get_messages()
    snapshot[0]["content"] = "Modified instructions."
    snapshot[1]["content"] = "Modified message."
    snapshot.clear()

    messages = memory.get_messages()

    assert messages[0]["content"] == SYSTEM_PROMPT
    assert messages[1]["content"] == "Original message."
