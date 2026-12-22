"""LiveKit adapter for the local Windows TTS provider."""

import asyncio
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from livekit.agents import tts
from livekit.agents.types import (
    APIConnectOptions,
    DEFAULT_API_CONNECT_OPTIONS,
)

from .tts import WindowsTTS


SAMPLE_RATE = 22050
NUM_CHANNELS = 1
SAMPLE_WIDTH = 2


class LiveKitWindowsTTS(tts.TTS):
    """Expose local Windows speech synthesis through LiveKit."""

    def __init__(self, provider=None, voice_name=None):

        super().__init__(
            capabilities=tts.TTSCapabilities(
                streaming=False,
                aligned_transcript=False,
            ),
            sample_rate=SAMPLE_RATE,
            num_channels=NUM_CHANNELS,
        )

        self._provider = (
            provider
            if provider is not None
            else WindowsTTS(voice_name=voice_name)
        )

        self._synthesis_lock = asyncio.Lock()

    def synthesize(
        self,
        text: str,
        *,
        conn_options: APIConnectOptions = (
            DEFAULT_API_CONNECT_OPTIONS
        ),
    ) -> tts.ChunkedStream:

        if not isinstance(text, str) or not text.strip():

            raise ValueError(
                "Synthesis text cannot be empty."
            )

        return WindowsChunkedStream(
            tts=self,
            input_text=text,
            conn_options=conn_options,
        )

    def _synthesize_pcm(self, text):

        with TemporaryDirectory(
            prefix="voice_agent_tts_"
        ) as directory:

            audio_path = Path(directory) / "output.wav"

            self._provider.synthesize(
                text,
                str(audio_path),
            )

            with wave.open(str(audio_path), "rb") as wav:

                if wav.getnchannels() != NUM_CHANNELS:

                    raise ValueError(
                        "Unexpected TTS channel count."
                    )

                if wav.getsampwidth() != SAMPLE_WIDTH:

                    raise ValueError(
                        "Unexpected TTS sample width."
                    )

                if wav.getframerate() != SAMPLE_RATE:

                    raise ValueError(
                        "Unexpected TTS sample rate."
                    )

                if wav.getcomptype() != "NONE":

                    raise ValueError(
                        "Compressed TTS audio is unsupported."
                    )

                frame_count = wav.getnframes()

                if frame_count <= 0:

                    raise ValueError(
                        "TTS generated empty audio."
                    )

                pcm = wav.readframes(frame_count)

                expected_bytes = (
                    frame_count
                    * NUM_CHANNELS
                    * SAMPLE_WIDTH
                )

                if len(pcm) != expected_bytes:

                    raise ValueError(
                        "TTS audio data is incomplete."
                    )

                return pcm

    async def _generate_pcm(self, text):

        async with self._synthesis_lock:

            task = asyncio.create_task(
                asyncio.to_thread(
                    self._synthesize_pcm,
                    text,
                )
            )

            try:

                return await asyncio.shield(task)

            except asyncio.CancelledError:

                try:
                    await task
                except Exception:
                    pass

                raise


class WindowsChunkedStream(tts.ChunkedStream):
    """Deliver locally synthesized PCM audio to LiveKit."""

    async def _run(self, output_emitter):

        pcm = await self._tts._generate_pcm(
            self._input_text
        )

        output_emitter.initialize(
            request_id=uuid4().hex,
            sample_rate=SAMPLE_RATE,
            num_channels=NUM_CHANNELS,
            mime_type="audio/pcm",
            frame_size_ms=200,
            stream=False,
        )

        output_emitter.push(pcm)
