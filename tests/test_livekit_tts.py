"""Tests for the local LiveKit Windows TTS adapter."""

import asyncio
import struct
import wave
from pathlib import Path

import pytest

from livekit.agents import tts

from src.livekit_tts import (
    LiveKitWindowsTTS,
    WindowsChunkedStream,
)


class MockProvider:

    def __init__(
        self,
        rate=22050,
        channels=1,
        width=2,
        frames=4410,
        error=None,
        truncate=False,
    ):

        self.rate = rate
        self.channels = channels
        self.width = width
        self.frames = frames
        self.error = error
        self.truncate = truncate
        self.paths = []
        self.texts = []

        self.pcm = (
            struct.pack("<h", 100)
            if width == 2
            else b"\x80"
        ) * frames * channels

    def synthesize(self, text, output_path):

        path = Path(output_path)

        self.paths.append(path)
        self.texts.append(text)

        if self.error is not None:
            raise self.error

        with wave.open(str(path), "wb") as wav:

            wav.setnchannels(self.channels)
            wav.setsampwidth(self.width)
            wav.setframerate(self.rate)
            wav.writeframes(self.pcm)

        if self.truncate:

            path.write_bytes(
                path.read_bytes()[:-2]
            )

        return path


def collect_audio(adapter, text):

    async def run():

        try:

            async with adapter.synthesize(text) as stream:

                return [
                    event async for event in stream
                ]

        finally:

            await adapter.aclose()

    return asyncio.run(run())


def test_adapter_capabilities():

    adapter = LiveKitWindowsTTS(
        provider=MockProvider()
    )

    assert isinstance(adapter, tts.TTS)

    assert issubclass(
        WindowsChunkedStream,
        tts.ChunkedStream,
    )

    assert adapter.capabilities.streaming is False
    assert adapter.capabilities.aligned_transcript is False
    assert adapter.sample_rate == 22050
    assert adapter.num_channels == 1


def test_pcm_extraction():

    provider = MockProvider()

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    pcm = adapter._synthesize_pcm(
        "Hello there."
    )

    assert pcm == provider.pcm


def test_text_forwarded_to_provider():

    provider = MockProvider()

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    adapter._synthesize_pcm(
        "I would like an appointment."
    )

    assert provider.texts == [
        "I would like an appointment."
    ]


def test_livekit_audio_delivery():

    provider = MockProvider()

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    events = collect_audio(
        adapter,
        "Hello there.",
    )

    assert events

    assert all(
        isinstance(event, tts.SynthesizedAudio)
        for event in events
    )

    assert all(
        event.frame.sample_rate == 22050
        for event in events
    )

    assert all(
        event.frame.num_channels == 1
        for event in events
    )

    delivered_pcm = b"".join(
        bytes(event.frame.data)
        for event in events
    )

    assert delivered_pcm == provider.pcm

    assert sum(
        event.frame.samples_per_channel
        for event in events
    ) == provider.frames


def test_multiple_audio_frames():

    provider = MockProvider(frames=13230)

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    events = collect_audio(
        adapter,
        "This is a longer audio sample.",
    )

    assert len(events) > 1

    assert b"".join(
        bytes(event.frame.data)
        for event in events
    ) == provider.pcm


@pytest.mark.parametrize(
    "text",
    ["", "   ", None, 123],
)
def test_invalid_text(text):

    provider = MockProvider()

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    with pytest.raises(
        ValueError,
        match="Synthesis text cannot be empty",
    ):

        adapter.synthesize(text)

    assert provider.paths == []


@pytest.mark.parametrize(
    "settings,message",
    [
        (
            {"channels": 2},
            "Unexpected TTS channel count",
        ),
        (
            {"width": 1},
            "Unexpected TTS sample width",
        ),
        (
            {"rate": 16000},
            "Unexpected TTS sample rate",
        ),
        (
            {"frames": 0},
            "TTS generated empty audio",
        ),
        (
            {"truncate": True},
            "TTS audio data is incomplete",
        ),
    ],
)
def test_invalid_audio_format(settings, message):

    provider = MockProvider(**settings)

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    with pytest.raises(
        ValueError,
        match=message,
    ):

        adapter._synthesize_pcm("Hello.")

    assert not provider.paths[0].exists()
    assert not provider.paths[0].parent.exists()


def test_temporary_file_cleanup():

    provider = MockProvider()

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    collect_audio(adapter, "Hello.")

    assert len(provider.paths) == 1
    assert not provider.paths[0].exists()
    assert not provider.paths[0].parent.exists()


def test_provider_error_and_cleanup():

    provider = MockProvider(
        error=RuntimeError("Simulated TTS failure")
    )

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated TTS failure",
    ):

        adapter._synthesize_pcm("Hello.")

    assert len(provider.paths) == 1
    assert not provider.paths[0].exists()
    assert not provider.paths[0].parent.exists()


def test_unique_synthesis_requests():

    provider = MockProvider()

    adapter = LiveKitWindowsTTS(
        provider=provider
    )

    async def run():

        try:

            async with adapter.synthesize(
                "First request."
            ) as stream:

                first = [
                    event async for event in stream
                ]

            async with adapter.synthesize(
                "Second request."
            ) as stream:

                second = [
                    event async for event in stream
                ]

            return first, second

        finally:

            await adapter.aclose()

    first, second = asyncio.run(run())

    assert first
    assert second

    assert (
        first[0].request_id
        != second[0].request_id
    )

    assert provider.paths[0] != provider.paths[1]

    assert all(
        not path.exists()
        for path in provider.paths
    )
