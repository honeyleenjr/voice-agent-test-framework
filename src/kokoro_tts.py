"""Local neural text-to-speech provider using Kokoro ONNX."""

from pathlib import Path
from threading import Lock

import soundfile as sf
from scipy.signal import resample_poly

from .config import get_setting


class KokoroTTS:
    """Generate natural speech compatible with the LiveKit adapter."""

    def __init__(self, voice_name=None):
        self.voice_name = voice_name or get_setting(
            "KOKORO_VOICE", "af_heart"
        )
        self.sample_rate = 22050
        self._model = None
        self._lock = Lock()

    def synthesize(self, text: str, output_path: str) -> Path:
        if not text.strip():
            raise ValueError("Text cannot be empty.")

        path = Path(output_path).resolve()

        if path.suffix.lower() != ".wav":
            raise ValueError("Output must be a WAV file.")

        path.parent.mkdir(parents=True, exist_ok=True)

        with self._lock:
            if self._model is None:
                from kokoro_onnx import Kokoro

                root = Path(__file__).resolve().parents[1]
                models = root / "models" / "kokoro"

                self._model = Kokoro(
                    str(models / "kokoro-v1.0.onnx"),
                    str(models / "voices-v1.0.bin"),
                )

            samples, rate = self._model.create(
                text,
                voice=self.voice_name,
                speed=1.0,
                lang="en-us",
            )

            if rate == 24000:
                samples = resample_poly(samples, 147, 160)
            elif rate != self.sample_rate:
                raise RuntimeError(
                    f"Unexpected Kokoro sample rate: {rate}"
                )

            sf.write(
                str(path),
                samples,
                self.sample_rate,
                subtype="PCM_16",
            )

        if path.stat().st_size <= 44:
            raise RuntimeError("No valid speech audio generated.")

        return path
