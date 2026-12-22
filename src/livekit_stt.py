"""LiveKit adapter for the local Faster Whisper STT provider."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from livekit import rtc
from livekit.agents import stt, utils

from .stt import FasterWhisperSTT


class LiveKitWhisperSTT(stt.STT):
    """Expose local file-based recognition through LiveKit."""

    def __init__(self, provider=None):

        super().__init__(
            capabilities=stt.STTCapabilities(
                streaming=False,
                interim_results=False,
            )
        )

        self._provider = (
            provider
            if provider is not None
            else FasterWhisperSTT()
        )

        self._recognition_lock = asyncio.Lock()

    def _transcribe_wav(self, wav_bytes):

        with TemporaryDirectory(
            prefix="voice_agent_stt_"
        ) as directory:

            audio_path = Path(directory) / "input.wav"

            audio_path.write_bytes(wav_bytes)

            return self._provider.transcribe(
                str(audio_path)
            )

    async def _recognize_impl(
        self,
        buffer,
        *,
        language,
        conn_options,
    ):

        if isinstance(buffer, rtc.AudioFrame):

            frame = buffer

        elif isinstance(buffer, list):

            if not buffer:
                raise ValueError(
                    "Audio buffer cannot be empty."
                )

            if not all(
                isinstance(item, rtc.AudioFrame)
                for item in buffer
            ):
                raise TypeError(
                    "Audio buffer must contain AudioFrames."
                )

            frame = utils.combine_frames(buffer)

        else:

            raise TypeError(
                "Expected AudioFrame or list of AudioFrames."
            )

        if frame.samples_per_channel <= 0:

            raise ValueError(
                "Audio frame cannot be empty."
            )

        wav_bytes = frame.to_wav_bytes()

        async with self._recognition_lock:

            task = asyncio.create_task(
                asyncio.to_thread(
                    self._transcribe_wav,
                    wav_bytes,
                )
            )

            try:

                text = await asyncio.shield(task)

            except asyncio.CancelledError:

                try:
                    await task
                except Exception:
                    pass

                raise

        alternatives = []

        if text.strip():

            alternatives.append(
                stt.SpeechData(
                    language="en",
                    text=text.strip(),
                )
            )

        return stt.SpeechEvent(
            type=stt.SpeechEventType.FINAL_TRANSCRIPT,
            request_id=uuid4().hex,
            alternatives=alternatives,
        )
