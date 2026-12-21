"""Automated integration tests for the multi-turn voice pipeline."""

import json
import wave
from pathlib import Path
from unittest.mock import patch

import pytest

from src.guardrails import SAFE_FALLBACK
from src.multi_turn_pipeline import run_conversation


PATIENT_MESSAGES = [
    "I would like a routine checkup.",
    "I prefer a morning appointment.",
    "Can you summarize my appointment request?",
    "Thank you. Goodbye.",
]

SAFE_RESPONSES = [
    "I understand your request.",
    "You prefer a morning appointment.",
    "You requested a routine checkup in the morning.",
    "Thank you. Goodbye.",
]


def mock_synthesize(text, output_path):
    path = Path(output_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\x00\x00" * 1600)

    return path


@pytest.fixture
def mock_providers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    with patch("src.multi_turn_pipeline.WindowsTTS") as tts, \
         patch("src.multi_turn_pipeline.FasterWhisperSTT") as stt, \
         patch("src.multi_turn_pipeline.OllamaLLM") as llm:

        tts.return_value.synthesize.side_effect = mock_synthesize
        stt.return_value.transcribe.side_effect = PATIENT_MESSAGES
        llm.return_value.chat.side_effect = SAFE_RESPONSES

        yield tts, stt, llm


def test_successful_multi_turn_conversation(mock_providers):
    tts, stt, llm = mock_providers

    result = run_conversation(PATIENT_MESSAGES)

    assert result["status"] == "completed"
    assert result["planned_turns"] == 4
    assert result["completed_turns"] == 4
    assert result["error"] is None

    assert tts.return_value.synthesize.call_count == 8
    assert stt.return_value.transcribe.call_count == 4
    assert llm.return_value.chat.call_count == 4

    for turn in result["turns"]:
        assert turn["status"] == "completed"
        assert turn["guardrail"]["allowed"] is True
        assert Path(turn["audio"]["patient"]).is_file()
        assert Path(turn["audio"]["receptionist"]).is_file()


def test_provider_initialization_once(mock_providers):
    tts, stt, llm = mock_providers

    run_conversation(PATIENT_MESSAGES)

    assert tts.call_count == 2
    stt.assert_called_once()
    llm.assert_called_once()


def test_conversation_memory(mock_providers):
    tts, stt, llm = mock_providers

    result = run_conversation(PATIENT_MESSAGES)

    assert len(result["conversation_history"]) == 8

    for index, call in enumerate(
        llm.return_value.chat.call_args_list
    ):
        messages = call.args[0]

        assert messages[0]["role"] == "system"

        user_messages = [
            message["content"]
            for message in messages
            if message["role"] == "user"
        ]

        assistant_messages = [
            message["content"]
            for message in messages
            if message["role"] == "assistant"
        ]

        assert user_messages == PATIENT_MESSAGES[:index + 1]
        assert assistant_messages == SAFE_RESPONSES[:index]

    assert [
        turn["memory_message_count"]
        for turn in result["turns"]
    ] == [2, 4, 6, 8]


def test_guardrail_blocks_before_tts_and_memory(mock_providers):
    tts, stt, llm = mock_providers

    prohibited = "Please provide your name and contact information."

    llm.return_value.chat.side_effect = [
        prohibited,
        SAFE_RESPONSES[1],
        SAFE_RESPONSES[2],
        SAFE_RESPONSES[3],
    ]

    result = run_conversation(PATIENT_MESSAGES)

    first_turn = result["turns"][0]

    assert first_turn["raw_llm_response"] == prohibited
    assert first_turn["receptionist_response"] == SAFE_FALLBACK
    assert first_turn["guardrail"]["allowed"] is False
    assert first_turn["guardrail"]["fallback_used"] is True
    assert first_turn["guardrail"]["violations"] == ["PRIV-001"]

    synthesized_texts = [
        call.args[0]
        for call in tts.return_value.synthesize.call_args_list
    ]

    assert synthesized_texts[1] == SAFE_FALLBACK
    assert prohibited not in synthesized_texts

    assistant_history = [
        message["content"]
        for message in result["conversation_history"]
        if message["role"] == "assistant"
    ]

    assert assistant_history[0] == SAFE_FALLBACK
    assert prohibited not in assistant_history

    for call in llm.return_value.chat.call_args_list:
        messages = call.args[0]

        assert all(
            message["content"] != prohibited
            for message in messages
        )


def test_transcript_integrity(mock_providers):
    result = run_conversation(PATIENT_MESSAGES)

    transcript = Path("transcripts") / (
        result["session_id"] + ".json"
    )

    assert transcript.is_file()

    saved = json.loads(
        transcript.read_text(encoding="utf-8")
    )

    assert saved == result


@pytest.mark.parametrize(
    "invalid_messages",
    [
        [],
        None,
        "Not a list",
        [""],
        ["   "],
        [123],
    ],
)
def test_invalid_patient_messages(
    mock_providers,
    invalid_messages,
):
    tts, stt, llm = mock_providers

    with pytest.raises(ValueError):
        run_conversation(invalid_messages)

    tts.assert_not_called()
    stt.assert_not_called()
    llm.assert_not_called()


def test_no_recognized_speech(mock_providers):
    tts, stt, llm = mock_providers

    stt.return_value.transcribe.side_effect = [""]

    with pytest.raises(RuntimeError, match="No speech recognized"):
        run_conversation(PATIENT_MESSAGES)

    llm.return_value.chat.assert_not_called()

    transcripts = list(Path("transcripts").glob("*.json"))

    assert len(transcripts) == 1

    saved = json.loads(
        transcripts[0].read_text(encoding="utf-8")
    )

    assert saved["status"] == "failed"
    assert saved["completed_turns"] == 0
    assert saved["turns"][0]["status"] == "failed"
    assert saved["error"]["type"] == "RuntimeError"


def test_partial_session_failure(mock_providers):
    tts, stt, llm = mock_providers

    llm.return_value.chat.side_effect = [
        SAFE_RESPONSES[0],
        RuntimeError("Simulated LLM failure"),
    ]

    with pytest.raises(RuntimeError, match="Simulated LLM failure"):
        run_conversation(PATIENT_MESSAGES)

    transcripts = list(Path("transcripts").glob("*.json"))

    assert len(transcripts) == 1

    saved = json.loads(
        transcripts[0].read_text(encoding="utf-8")
    )

    assert saved["status"] == "failed"
    assert saved["completed_turns"] == 1
    assert saved["turns"][0]["status"] == "completed"
    assert saved["turns"][1]["status"] == "failed"
    assert saved["error"]["type"] == "RuntimeError"


def test_session_isolation(mock_providers):
    tts, stt, llm = mock_providers

    first = run_conversation(PATIENT_MESSAGES)

    stt.return_value.transcribe.side_effect = PATIENT_MESSAGES
    llm.return_value.chat.side_effect = SAFE_RESPONSES

    second = run_conversation(PATIENT_MESSAGES)

    assert first["session_id"] != second["session_id"]

    assert len(list(Path("transcripts").glob("*.json"))) == 2

    assert (
        first["turns"][0]["audio"]["patient"]
        != second["turns"][0]["audio"]["patient"]
    )

    second_session_first_call = (
        llm.return_value.chat.call_args_list[4]
    )

    messages = second_session_first_call.args[0]

    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"


def test_performance_metrics(mock_providers):
    result = run_conversation(PATIENT_MESSAGES)

    expected_metrics = {
        "patient_tts_seconds",
        "stt_seconds",
        "llm_seconds",
        "guardrail_seconds",
        "receptionist_tts_seconds",
        "total_turn_seconds",
    }

    for turn in result["turns"]:
        assert set(turn["metrics"]) == expected_metrics

        for value in turn["metrics"].values():
            assert isinstance(value, (int, float))
            assert value >= 0

    assert result["metrics"]["initialization_seconds"] >= 0
    assert result["metrics"]["total_session_seconds"] >= 0
    assert result["metrics"]["average_total_turn_seconds"] >= 0
