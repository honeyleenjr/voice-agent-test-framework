"""Automated tests for the Windows TTS provider."""

import subprocess
import wave
from unittest.mock import patch

import pytest

from src.tts import WindowsTTS


def test_successful_synthesis(tmp_path):
    output = tmp_path / "speech.wav"

    def mock_synthesis(*args, **kwargs):
        with wave.open(str(output), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(16000)
            audio.writeframes(b"\x00\x00" * 1600)

    with patch(
        "src.tts.subprocess.run",
        side_effect=mock_synthesis
    ):
        result = WindowsTTS().synthesize("Hello", str(output))

    assert result == output.resolve()
    assert result.is_file()


def test_empty_text(tmp_path):
    with pytest.raises(ValueError, match="Text cannot be empty"):
        WindowsTTS().synthesize("", str(tmp_path / "test.wav"))


def test_invalid_output_format(tmp_path):
    with pytest.raises(ValueError, match="Output must be a WAV file"):
        WindowsTTS().synthesize("Hello", str(tmp_path / "test.mp3"))


def test_synthesis_failure(tmp_path):
    with patch(
        "src.tts.subprocess.run",
        side_effect=subprocess.CalledProcessError(1, "powershell.exe")
    ):
        with pytest.raises(RuntimeError, match="Speech synthesis failed"):
            WindowsTTS().synthesize("Hello", str(tmp_path / "test.wav"))


def test_missing_output(tmp_path):
    with patch("src.tts.subprocess.run"):
        with pytest.raises(RuntimeError, match="No valid speech audio"):
            WindowsTTS().synthesize("Hello", str(tmp_path / "test.wav"))


def test_voice_selection():
    tts = WindowsTTS("Microsoft Zira Desktop")

    assert tts.voice_name == "Microsoft Zira Desktop"
