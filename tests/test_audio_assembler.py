"""Regression tests for conversation audio assembly."""

import json
import wave
from pathlib import Path

import pytest

from src.audio_assembler import assemble_conversation


def write_wav(path, data, rate=22050, width=2):

    with wave.open(str(path), "wb") as wav:

        wav.setnchannels(1)
        wav.setsampwidth(width)
        wav.setframerate(rate)
        wav.writeframes(data)


@pytest.fixture
def session(tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)

    session_id = "test_session"

    directory = Path("recordings") / session_id
    directory.mkdir(parents=True)

    transcript_dir = Path("transcripts")
    transcript_dir.mkdir()

    segments = [
        b"\x01\x00" * 100,
        b"\x02\x00" * 100,
        b"\x03\x00" * 100,
        b"\x04\x00" * 100,
    ]

    turns = []

    for index in range(1, 3):

        patient = directory / f"turn_{index:02d}_patient.wav"

        receptionist = (
            directory / f"turn_{index:02d}_receptionist.wav"
        )

        write_wav(patient, segments[(index - 1) * 2])

        write_wav(
            receptionist,
            segments[(index - 1) * 2 + 1],
        )

        turns.append({
            "turn": index,
            "status": "completed",
            "audio": {
                "patient": str(patient),
                "receptionist": str(receptionist),
            },
        })

    transcript = {
        "session_id": session_id,
        "status": "completed",
        "planned_turns": 2,
        "completed_turns": 2,
        "turns": turns,
    }

    transcript_path = (
        transcript_dir / f"{session_id}.json"
    )

    transcript_path.write_text(
        json.dumps(transcript),
        encoding="utf-8",
    )

    return {
        "transcript": transcript,
        "path": transcript_path,
        "directory": directory,
        "segments": segments,
    }


def save_transcript(session):

    session["path"].write_text(
        json.dumps(session["transcript"]),
        encoding="utf-8",
    )


def test_successful_assembly(session):

    result = assemble_conversation(session["path"])

    assert result["source_files"] == 4
    assert result["completed_turns"] == 2
    assert result["sample_rate"] == 22050
    assert result["channels"] == 1
    assert result["bit_depth"] == 16

    assert Path(result["output_path"]).is_file()


def test_exact_audio_order_and_silence(session):

    result = assemble_conversation(
        session["path"],
        gap_seconds=0.5,
    )

    silence = b"\x00" * (11025 * 2)

    expected = silence.join(session["segments"])

    with wave.open(result["output_path"], "rb") as wav:

        actual = wav.readframes(wav.getnframes())

        assert actual == expected
        assert wav.getnframes() == 33475


def test_zero_gap(session):

    result = assemble_conversation(
        session["path"],
        gap_seconds=0,
    )

    with wave.open(result["output_path"], "rb") as wav:

        assert wav.getnframes() == 400

        assert wav.readframes(400) == b"".join(
            session["segments"]
        )


def test_custom_gap(session):

    result = assemble_conversation(
        session["path"],
        gap_seconds=0.25,
    )

    expected_gap_frames = round(0.25 * 22050) * 3

    assert result["gap_frames"] == expected_gap_frames

    assert result["combined_frames"] == (
        400 + expected_gap_frames
    )


@pytest.mark.parametrize(
    "gap",
    [-1, 11, float("nan"), float("inf"), True, "0.5"],
)
def test_invalid_gap_rejected(session, gap):

    with pytest.raises(ValueError, match="Gap"):

        assemble_conversation(
            session["path"],
            gap_seconds=gap,
        )


def test_incomplete_session_rejected(session):

    session["transcript"]["status"] = "failed"

    save_transcript(session)

    with pytest.raises(ValueError, match="completed sessions"):

        assemble_conversation(session["path"])


def test_empty_turns_rejected(session):

    session["transcript"]["turns"] = []

    save_transcript(session)

    with pytest.raises(ValueError, match="No conversation turns"):

        assemble_conversation(session["path"])


def test_inconsistent_turn_counts_rejected(session):

    session["transcript"]["completed_turns"] = 1

    save_transcript(session)

    with pytest.raises(ValueError, match="Inconsistent turn counts"):

        assemble_conversation(session["path"])


def test_invalid_turn_order_rejected(session):

    session["transcript"]["turns"][0]["turn"] = 2

    save_transcript(session)

    with pytest.raises(ValueError, match="turn order"):

        assemble_conversation(session["path"])


def test_incomplete_turn_rejected(session):

    session["transcript"]["turns"][0]["status"] = "failed"

    save_transcript(session)

    with pytest.raises(ValueError, match="Incomplete conversation turn"):

        assemble_conversation(session["path"])


def test_missing_audio_rejected(session):

    path = Path(
        session["transcript"]["turns"][0]["audio"]["patient"]
    )

    path.unlink()

    with pytest.raises(FileNotFoundError):

        assemble_conversation(session["path"])


def test_duplicate_audio_rejected(session):

    audio = session["transcript"]["turns"][0]["audio"]

    audio["receptionist"] = audio["patient"]

    save_transcript(session)

    with pytest.raises(ValueError, match="Duplicate audio"):

        assemble_conversation(session["path"])


def test_incompatible_sample_rate_rejected(session):

    path = Path(
        session["transcript"]["turns"][1]["audio"]["patient"]
    )

    write_wav(path, b"\x01\x00" * 100, rate=16000)

    with pytest.raises(ValueError, match="Incompatible audio format"):

        assemble_conversation(session["path"])


def test_unsupported_bit_depth_rejected(session):

    path = Path(
        session["transcript"]["turns"][0]["audio"]["patient"]
    )

    write_wav(path, b"\x80" * 100, width=1)

    with pytest.raises(ValueError, match="16-bit PCM"):

        assemble_conversation(session["path"])


def test_empty_audio_rejected(session):

    path = Path(
        session["transcript"]["turns"][0]["audio"]["patient"]
    )

    write_wav(path, b"")

    with pytest.raises(ValueError, match="Empty audio recording"):

        assemble_conversation(session["path"])


def test_truncated_audio_rejected(session):

    path = Path(
        session["transcript"]["turns"][0]["audio"]["patient"]
    )

    path.write_bytes(path.read_bytes()[:-20])

    with pytest.raises(ValueError, match="Incomplete audio frame data"):

        assemble_conversation(session["path"])


def test_existing_output_not_overwritten(session):

    result = assemble_conversation(session["path"])

    output = Path(result["output_path"])

    original = output.read_bytes()

    with pytest.raises(FileExistsError):

        assemble_conversation(session["path"])

    assert output.read_bytes() == original


def test_original_recordings_preserved(session):

    originals = {
        path: path.read_bytes()
        for path in session["directory"].glob("*.wav")
    }

    transcript_before = session["path"].read_bytes()

    assemble_conversation(session["path"])

    for path, content in originals.items():

        assert path.read_bytes() == content

    assert session["path"].read_bytes() == transcript_before


def test_invalid_session_identifier_rejected(session):

    session["transcript"]["session_id"] = "../outside"

    save_transcript(session)

    with pytest.raises(ValueError, match="Invalid session identifier"):

        assemble_conversation(session["path"])


def test_external_audio_path_rejected(session):

    outside = Path("outside.wav")

    write_wav(outside, b"\x01\x00" * 100)

    session["transcript"]["turns"][0]["audio"]["patient"] = (
        str(outside)
    )

    save_transcript(session)

    with pytest.raises(ValueError, match="Audio outside session directory"):

        assemble_conversation(session["path"])


def test_no_temporary_files_after_success(session):

    assemble_conversation(session["path"])

    assert not list(
        session["directory"].glob("*.tmp")
    )


def test_no_output_after_validation_failure(session):

    session["transcript"]["turns"][0]["status"] = "failed"

    save_transcript(session)

    with pytest.raises(ValueError):

        assemble_conversation(session["path"])

    assert not (
        session["directory"] / "conversation.wav"
    ).exists()

    assert not list(
        session["directory"].glob("*.tmp")
    )
