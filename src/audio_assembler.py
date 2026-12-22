"""Assemble individual voice recordings into complete conversations."""

import argparse
import json
import math
import wave
from pathlib import Path
from uuid import uuid4


def assemble_conversation(transcript_path, gap_seconds=0.5):
    """Create a combined WAV from a completed session transcript."""

    if (
        isinstance(gap_seconds, bool)
        or not isinstance(gap_seconds, (int, float))
        or not math.isfinite(gap_seconds)
        or not 0 <= gap_seconds <= 10
    ):
        raise ValueError(
            "Gap must be between 0 and 10 seconds."
        )

    transcript_path = Path(transcript_path)

    transcript = json.loads(
        transcript_path.read_text(encoding="utf-8")
    )

    if transcript["status"] != "completed":
        raise ValueError(
            "Only completed sessions can be assembled."
        )

    turns = transcript["turns"]

    if not turns:
        raise ValueError("No conversation turns found.")

    if (
        len(turns) != transcript["completed_turns"]
        or len(turns) != transcript["planned_turns"]
    ):
        raise ValueError("Inconsistent turn counts.")

    session_id = transcript["session_id"]

    if (
        not isinstance(session_id, str)
        or not session_id
        or Path(session_id).name != session_id
        or session_id in (".", "..")
        or ":" in session_id
        or "/" in session_id
        or "\\" in session_id
    ):
        raise ValueError("Invalid session identifier.")

    session_dir = (
        Path("recordings") / session_id
    ).resolve()

    audio_paths = []

    for index, turn in enumerate(turns, start=1):

        if turn["turn"] != index:
            raise ValueError("Invalid conversation turn order.")

        if turn["status"] != "completed":
            raise ValueError("Incomplete conversation turn.")

        for role in ("patient", "receptionist"):

            path = Path(turn["audio"][role]).resolve()

            if path.parent != session_dir:
                raise ValueError(
                    f"Audio outside session directory: {path}"
                )

            if not path.is_file():
                raise FileNotFoundError(path)

            audio_paths.append(path)

    if len(set(audio_paths)) != len(audio_paths):
        raise ValueError("Duplicate audio recording paths.")

    output_path = session_dir / "conversation.wav"

    if output_path.resolve() in audio_paths:
        raise ValueError("Output overlaps source audio.")

    if output_path.exists():
        raise FileExistsError(
            f"Combined recording already exists: {output_path}"
        )

    audio_format = None
    segments = []
    total_source_frames = 0

    for path in audio_paths:

        with wave.open(str(path), "rb") as wav:

            current_format = (
                wav.getnchannels(),
                wav.getsampwidth(),
                wav.getframerate(),
                wav.getcomptype(),
            )

            if audio_format is None:
                audio_format = current_format

            elif current_format != audio_format:
                raise ValueError(
                    f"Incompatible audio format: {path}"
                )

            channels, width, rate, compression = current_format

            if compression != "NONE" or width != 2:
                raise ValueError(
                    "Only uncompressed 16-bit PCM is supported."
                )

            frames = wav.getnframes()

            if frames <= 0:
                raise ValueError(f"Empty audio recording: {path}")

            data = wav.readframes(frames)

            expected_bytes = frames * channels * width

            if len(data) != expected_bytes:
                raise ValueError(
                    f"Incomplete audio frame data: {path}"
                )

            segments.append(data)
            total_source_frames += frames

    channels, width, rate, compression = audio_format

    gap_frames = round(gap_seconds * rate)

    silence = b"\x00" * (
        gap_frames * channels * width
    )

    temporary_path = session_dir / (
        f".conversation_{uuid4().hex}.tmp"
    )

    try:

        with wave.open(str(temporary_path), "wb") as output:

            output.setnchannels(channels)
            output.setsampwidth(width)
            output.setframerate(rate)

            for index, segment in enumerate(segments):

                if index > 0:
                    output.writeframesraw(silence)

                output.writeframesraw(segment)

        temporary_path.rename(output_path)

    finally:

        if temporary_path.exists():
            temporary_path.unlink()

    total_gap_frames = gap_frames * (len(segments) - 1)

    total_frames = total_source_frames + total_gap_frames

    return {
        "session_id": session_id,
        "output_path": str(output_path),
        "source_files": len(audio_paths),
        "completed_turns": len(turns),
        "channels": channels,
        "bit_depth": width * 8,
        "sample_rate": rate,
        "gap_seconds": gap_seconds,
        "source_frames": total_source_frames,
        "gap_frames": total_gap_frames,
        "combined_frames": total_frames,
        "source_duration_seconds": round(
            total_source_frames / rate, 3
        ),
        "combined_duration_seconds": round(
            total_frames / rate, 3
        ),
        "output_bytes": output_path.stat().st_size,
    }


def main():

    parser = argparse.ArgumentParser(
        description="Assemble a complete conversation WAV."
    )

    parser.add_argument(
        "transcript",
        help="Path to a completed session transcript."
    )

    parser.add_argument(
        "--gap",
        type=float,
        default=0.5,
        help="Silence between audio segments in seconds."
    )

    args = parser.parse_args()

    result = assemble_conversation(
        args.transcript,
        gap_seconds=args.gap,
    )

    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    main()
