"""Automated tests for the Faster Whisper STT provider."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from src.stt import FasterWhisperSTT


@pytest.fixture
def stt():
    with patch("src.stt.WhisperModel"):
        yield FasterWhisperSTT()


def test_successful_transcription(stt, tmp_path):
    audio = tmp_path / "sample.wav"
    audio.write_bytes(b"mock audio")

    stt.model.transcribe.return_value = (
        iter([
            SimpleNamespace(text=" Hello,"),
            SimpleNamespace(text=" how are you?")
        ]),
        None,
    )

    assert stt.transcribe(str(audio)) == "Hello, how are you?"


def test_missing_audio_file(stt, tmp_path):
    with pytest.raises(FileNotFoundError):
        stt.transcribe(str(tmp_path / "missing.wav"))


def test_empty_audio_file(stt, tmp_path):
    audio = tmp_path / "empty.wav"
    audio.touch()

    with pytest.raises(ValueError, match="Audio file is empty"):
        stt.transcribe(str(audio))


def test_transcription_failure(stt, tmp_path):
    audio = tmp_path / "invalid.wav"
    audio.write_bytes(b"invalid audio")

    stt.model.transcribe.side_effect = RuntimeError(
        "Invalid audio format"
    )

    with pytest.raises(RuntimeError, match="Audio transcription failed"):
        stt.transcribe(str(audio))


def test_no_detected_speech(stt, tmp_path):
    audio = tmp_path / "silence.wav"
    audio.write_bytes(b"mock audio")

    stt.model.transcribe.return_value = (iter([]), None)

    assert stt.transcribe(str(audio)) == ""
