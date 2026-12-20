"""Local speech-to-text provider using Faster Whisper."""

from pathlib import Path

from faster_whisper import WhisperModel

from .config import get_setting


class FasterWhisperSTT:
    """Transcribe audio files using a local Whisper model."""

    def __init__(self):
        self.model_name = get_setting(
            "WHISPER_MODEL", "base.en"
        )
        self.device = get_setting(
            "WHISPER_DEVICE", "cpu"
        )
        self.compute_type = get_setting(
            "WHISPER_COMPUTE_TYPE", "int8"
        )

        self.model = WhisperModel(
            self.model_name,
            device=self.device,
            compute_type=self.compute_type,
            local_files_only=True,
        )

    def transcribe(self, audio_path: str) -> str:
        """Convert an audio file into text."""

        path = Path(audio_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"Audio file not found: {path}"
            )

        if path.stat().st_size == 0:
            raise ValueError("Audio file is empty.")

        try:
            segments, info = self.model.transcribe(
                str(path),
                language="en",
                vad_filter=True,
                beam_size=5,
            )

            text = " ".join(
                segment.text.strip()
                for segment in segments
            ).strip()

        except Exception as exc:
            raise RuntimeError(
                f"Audio transcription failed: {exc}"
            ) from exc

        return text
