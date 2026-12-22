"""Local audio input and recording output for LiveKit testing."""

import asyncio
import wave
import time
from pathlib import Path

from livekit import rtc
from livekit.agents.voice import io


class LocalAudioInput(io.AudioInput):
    """Feed prerecorded WAV audio into AgentSession."""

    def __init__(self):
        super().__init__(label="local_wav_input")
        self._queue = asyncio.Queue()

    async def __anext__(self):
        frame = await self._queue.get()

        if frame is None:
            raise StopAsyncIteration

        return frame

    async def feed_wav(self, path):
        """Feed PCM WAV frames at real-time speed."""

        with wave.open(str(path), "rb") as wav:

            sample_rate = wav.getframerate()
            channels = wav.getnchannels()

            if wav.getsampwidth() != 2:
                raise ValueError("Expected 16-bit PCM audio.")

            frame_samples = sample_rate // 50

            while True:

                data = wav.readframes(frame_samples)

                if not data:
                    break

                samples = len(data) // (2 * channels)

                frame = rtc.AudioFrame(
                    data=data,
                    sample_rate=sample_rate,
                    num_channels=channels,
                    samples_per_channel=samples,
                )

                await self._queue.put(frame)
                await asyncio.sleep(samples / sample_rate)

        await self.feed_silence(sample_rate=sample_rate)

    async def feed_silence(
        self,
        duration=1.5,
        sample_rate=16000,
    ):
        """Provide trailing silence for VAD endpointing."""

        samples = sample_rate // 50

        for _ in range(int(duration * 50)):

            frame = rtc.AudioFrame(
                data=bytes(samples * 2),
                sample_rate=sample_rate,
                num_channels=1,
                samples_per_channel=samples,
            )

            await self._queue.put(frame)
            await asyncio.sleep(0.02)

    async def close(self):
        await self._queue.put(None)


class LocalAudioOutput(io.AudioOutput):
    """Capture synthesized patient speech as WAV files."""

    def __init__(self, directory):

        super().__init__(
            label="local_wav_output",
            capabilities=io.AudioOutputCapabilities(
                pause=False,
            ),
            sample_rate=22050,
        )

        self.directory = Path(directory)
        self.directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._frames = []
        self._duration = 0.0
        self._segment = 0
        self._started_at = None

        self.completed = asyncio.Queue()
        self.saved_files = []

    async def capture_frame(self, frame):

        await super().capture_frame(frame)

        if self._started_at is None:
            self._started_at = time.time()

            self.on_playback_started(
                created_at=self._started_at,
            )

        self._frames.append(frame)

        self._duration += (
            frame.samples_per_channel
            / frame.sample_rate
        )

    def flush(self):

        super().flush()

        if not self._frames:
            return

        self._segment += 1

        path = self.directory / (
            f"patient_{self._segment:03d}.wav"
        )

        first = self._frames[0]

        with wave.open(str(path), "wb") as wav:

            wav.setnchannels(first.num_channels)
            wav.setsampwidth(2)
            wav.setframerate(first.sample_rate)

            for frame in self._frames:
                wav.writeframes(bytes(frame.data))

        duration = self._duration

        self.saved_files.append(path)

        self._frames.clear()
        self._duration = 0.0
        self._started_at = None

        self.on_playback_finished(
            playback_position=duration,
            interrupted=False,
        )

        self.completed.put_nowait(path)

    def clear_buffer(self):

        had_audio = bool(self._frames)

        self._frames.clear()
        self._duration = 0.0
        self._started_at = None

        super().flush()

        if had_audio:
            self.on_playback_finished(
                playback_position=0.0,
                interrupted=True,
            )

    async def wait_for_audio(self, timeout=180):

        return await asyncio.wait_for(
            self.completed.get(),
            timeout=timeout,
        )

