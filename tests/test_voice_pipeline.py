"""Automated orchestration tests for the local voice pipeline."""

import json
import wave
from pathlib import Path
from unittest.mock import patch

import pytest

from src.voice_pipeline import (
    RECEPTIONIST_PROMPT,
    run_voice_exchange,
)


PATIENT_TEXT = "Hello, I would like to schedule an appointment."
RECEPTIONIST_TEXT = "What type of appointment do you need?"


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

    with patch("src.voice_pipeline.WindowsTTS") as tts, \
         patch("src.voice_pipeline.FasterWhisperSTT") as stt, \
         patch("src.voice_pipeline.OllamaLLM") as llm:

        tts.return_value.synthesize.side_effect = mock_synthesize
        stt.return_value.transcribe.return_value = PATIENT_TEXT
        llm.return_value.generate.return_value = RECEPTIONIST_TEXT

        yield tts, stt, llm


def test_successful_voice_exchange(mock_providers):
    tts, stt, llm = mock_providers

    result = run_voice_exchange(PATIENT_TEXT)

    assert result["mode"] == "local_voice_exchange"
    assert result["patient_input"] == PATIENT_TEXT
    assert result["recognized_text"] == PATIENT_TEXT
    assert result["receptionist_response"] == RECEPTIONIST_TEXT

    assert Path(result["audio"]["patient"]).is_file()
    assert Path(result["audio"]["receptionist"]).is_file()

    assert tts.return_value.synthesize.call_count == 2

    stt.return_value.transcribe.assert_called_once_with(
        str(Path(result["audio"]["patient"]).resolve())
    )

    llm.return_value.generate.assert_called_once_with(
        PATIENT_TEXT,
        system_prompt=RECEPTIONIST_PROMPT
    )


def test_empty_patient_input(mock_providers):
    tts, stt, llm = mock_providers

    with pytest.raises(ValueError, match="Patient text cannot be empty"):
        run_voice_exchange("   ")

    tts.assert_not_called()
    stt.assert_not_called()
    llm.assert_not_called()


def test_no_recognized_speech(mock_providers):
    tts, stt, llm = mock_providers

    stt.return_value.transcribe.return_value = ""

    with pytest.raises(
        RuntimeError,
        match="No patient speech was recognized"
    ):
        run_voice_exchange(PATIENT_TEXT)

    llm.return_value.generate.assert_not_called()

    assert tts.return_value.synthesize.call_count == 1
    assert not list(Path("transcripts").glob("*.json"))


def test_transcript_integrity(mock_providers):
    result = run_voice_exchange(PATIENT_TEXT)

    transcript = Path("transcripts") / (
        result["session_id"] + ".json"
    )

    assert transcript.is_file()

    saved = json.loads(
        transcript.read_text(encoding="utf-8")
    )

    assert saved == result


def test_unique_session_ids(mock_providers):
    first = run_voice_exchange(PATIENT_TEXT)
    second = run_voice_exchange(PATIENT_TEXT)

    assert first["session_id"] != second["session_id"]
    assert first["audio"]["patient"] != second["audio"]["patient"]
    assert first["audio"]["receptionist"] != second["audio"]["receptionist"]

    assert len(list(Path("transcripts").glob("*.json"))) == 2


def test_performance_metrics(mock_providers):
    result = run_voice_exchange(PATIENT_TEXT)

    expected_metrics = {
        "patient_tts_seconds",
        "stt_seconds",
        "llm_seconds",
        "receptionist_tts_seconds",
        "total_pipeline_seconds",
    }

    assert set(result["metrics"]) == expected_metrics

    for value in result["metrics"].values():
        assert isinstance(value, (int, float))
        assert value >= 0
