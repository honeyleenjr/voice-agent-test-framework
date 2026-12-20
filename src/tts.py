"""Local text-to-speech provider using Windows Speech."""

import os
import subprocess
from pathlib import Path

from .config import get_setting


class WindowsTTS:
    """Convert text into speech using installed Windows voices."""

    def __init__(self, voice_name=None):
        self.voice_name = voice_name or get_setting(
            "TTS_VOICE", "Microsoft David Desktop"
        )
        self.timeout = 60

    def synthesize(self, text: str, output_path: str) -> Path:
        """Generate a WAV audio file from text."""

        if not text.strip():
            raise ValueError("Text cannot be empty.")

        path = Path(output_path).resolve()

        if path.suffix.lower() != ".wav":
            raise ValueError("Output must be a WAV file.")

        path.parent.mkdir(parents=True, exist_ok=True)

        script = """
        $ErrorActionPreference = 'Stop'
        Add-Type -AssemblyName System.Speech

        $voice = New-Object System.Speech.Synthesis.SpeechSynthesizer

        try {
            $voice.SelectVoice($env:TTS_INPUT_VOICE)
            $voice.SetOutputToWaveFile($env:TTS_OUTPUT_PATH)
            $voice.Speak($env:TTS_INPUT_TEXT)
        }
        finally {
            $voice.Dispose()
        }
        """

        env = os.environ.copy()
        env["TTS_INPUT_VOICE"] = self.voice_name
        env["TTS_OUTPUT_PATH"] = str(path)
        env["TTS_INPUT_TEXT"] = text

        try:
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    script,
                ],
                env=env,
                check=True,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )

        except (subprocess.SubprocessError, OSError) as exc:
            raise RuntimeError(
                f"Speech synthesis failed: {exc}"
            ) from exc

        if not path.is_file() or path.stat().st_size <= 44:
            raise RuntimeError(
                "No valid speech audio was generated."
            )

        return path
