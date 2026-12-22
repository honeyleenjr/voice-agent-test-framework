"""Tests for the local LiveKit STT adapter."""

import asyncio
import struct
import wave
from pathlib import Path

import pytest

from livekit import rtc
from livekit.agents import stt

from src.livekit_stt import LiveKitWhisperSTT


class MockProvider:

    def __init__(
        self,
        response="I would like an appointment.",
        error=None,
    ):

        self.response = response
        self.error = error
        self.paths = []
        self.audio = []
        self.formats = []

    def transcribe(self, audio_path):

        path = Path(audio_path)

        self.paths.append(path)

        assert path.is_file()

        with wave.open(str(path), "rb") as wav:

            self.formats.append(
                (
                    wav.getnchannels(),
                    wav.getsampwidth(),
                    wav.getframerate(),
                )
            )

            self.audio.append(
                wav.readframes(wav.getnframes())
            )

        if self.error is not None:
            raise self.error

        return self.response


def make_frame(value=100, samples=160, rate=16000):

    data = struct.pack(
        f"<{samples}h",
        *([value] * samples),
    )

    return rtc.AudioFrame(
        data=data,
        sample_rate=rate,
        num_channels=1,
        samples_per_channel=samples,
    )


def recognize(adapter, buffer):

    async def run():

        try:

            return await adapter.recognize(buffer)

        finally:

            await adapter.aclose()

    return asyncio.run(run())


def test_adapter_capabilities():

    adapter = LiveKitWhisperSTT(
        provider=MockProvider()
    )

    assert isinstance(adapter, stt.STT)
    assert adapter.capabilities.streaming is False
    assert adapter.capabilities.interim_results is False


def test_single_frame_recognition():

    provider = MockProvider()
    adapter = LiveKitWhisperSTT(provider=provider)

    event = recognize(adapter, make_frame())

    assert event.type == (
        stt.SpeechEventType.FINAL_TRANSCRIPT
    )

    assert event.alternatives[0].text == (
        "I would like an appointment."
    )

    assert event.alternatives[0].language == "en"
    assert event.request_id


def test_multiple_frame_recognition():

    provider = MockProvider()
    adapter = LiveKitWhisperSTT(provider=provider)

    first = make_frame(value=100)
    second = make_frame(value=200)

    event = recognize(adapter, [first, second])

    expected = (
        bytes(first.data) + bytes(second.data)
    )

    assert provider.audio[0] == expected
    assert len(event.alternatives) == 1


def test_audio_format_preserved():

    provider = MockProvider()
    adapter = LiveKitWhisperSTT(provider=provider)

    recognize(adapter, make_frame(rate=22050))

    assert provider.formats == [(1, 2, 22050)]


def test_exact_pcm_preservation():

    provider = MockProvider()
    adapter = LiveKitWhisperSTT(provider=provider)

    frame = make_frame(value=-250)

    recognize(adapter, frame)

    assert provider.audio[0] == bytes(frame.data)


def test_empty_recognition_result():

    provider = MockProvider(response="")
    adapter = LiveKitWhisperSTT(provider=provider)

    event = recognize(adapter, make_frame())

    assert event.type == (
        stt.SpeechEventType.FINAL_TRANSCRIPT
    )

    assert event.alternatives == []


def test_whitespace_recognition_result():

    provider = MockProvider(response="   ")
    adapter = LiveKitWhisperSTT(provider=provider)

    event = recognize(adapter, make_frame())

    assert event.alternatives == []


def test_transcript_whitespace_trimmed():

    provider = MockProvider(
        response="  Hello there.  "
    )

    adapter = LiveKitWhisperSTT(provider=provider)

    event = recognize(adapter, make_frame())

    assert event.alternatives[0].text == "Hello there."


@pytest.mark.parametrize(
    "buffer,expected_error",
    [
        ([], ValueError),
        ("invalid audio", TypeError),
        ([None], TypeError),
        (None, TypeError),
    ],
)
def test_invalid_audio_buffers(buffer, expected_error):

    provider = MockProvider()
    adapter = LiveKitWhisperSTT(provider=provider)

    async def run():

        try:

            with pytest.raises(expected_error):

                await adapter._recognize_impl(
                    buffer,
                    language="en",
                    conn_options=None,
                )

        finally:

            await adapter.aclose()

    asyncio.run(run())

    assert provider.paths == []


def test_temporary_file_cleanup():

    provider = MockProvider()
    adapter = LiveKitWhisperSTT(provider=provider)

    recognize(adapter, make_frame())

    assert len(provider.paths) == 1
    assert not provider.paths[0].exists()
    assert not provider.paths[0].parent.exists()


def test_provider_error_and_cleanup():

    provider = MockProvider(
        error=RuntimeError("Simulated STT failure")
    )

    adapter = LiveKitWhisperSTT(provider=provider)

    async def run():

        try:

            with pytest.raises(
                RuntimeError,
                match="Simulated STT failure",
            ):

                await adapter._recognize_impl(
                    make_frame(),
                    language="en",
                    conn_options=None,
                )

        finally:

            await adapter.aclose()

    asyncio.run(run())

    assert len(provider.paths) == 1
    assert not provider.paths[0].exists()
    assert not provider.paths[0].parent.exists()


def test_unique_recognition_requests():

    provider = MockProvider()
    adapter = LiveKitWhisperSTT(provider=provider)

    async def run():

        try:

            first = await adapter.recognize(
                make_frame()
            )

            second = await adapter.recognize(
                make_frame()
            )

            return first, second

        finally:

            await adapter.aclose()

    first, second = asyncio.run(run())

    assert first.request_id != second.request_id
    assert provider.paths[0] != provider.paths[1]

    assert all(
        not path.exists()
        for path in provider.paths
    )
