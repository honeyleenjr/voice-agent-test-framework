"""Local single-exchange voice pipeline."""

import json
import time
from pathlib import Path
from uuid import uuid4

from .config import get_setting
from .llm import OllamaLLM
from .stt import FasterWhisperSTT
from .tts import WindowsTTS


RECEPTIONIST_PROMPT = (
    "You are a receptionist in a simulated medical office. "
    "Be polite and concise. "
    "Never invent office hours, policies, or appointment availability. "
    "Do not request sensitive personal information. "
    "Do not provide medical advice. "
    "Respond in one or two short sentences."
)


def run_voice_exchange(patient_text: str) -> dict:
    if not patient_text.strip():
        raise ValueError("Patient text cannot be empty.")

    session_id = uuid4().hex

    audio_dir = Path("recordings") / session_id
    audio_dir.mkdir(parents=True, exist_ok=True)

    transcript_dir = Path("transcripts")
    transcript_dir.mkdir(exist_ok=True)

    patient_tts = WindowsTTS(
        get_setting("PATIENT_VOICE", "Microsoft David Desktop")
    )

    receptionist_tts = WindowsTTS(
        get_setting("RECEPTIONIST_VOICE", "Microsoft Zira Desktop")
    )

    stt = FasterWhisperSTT()
    llm = OllamaLLM()

    metrics = {}
    pipeline_start = time.perf_counter()

    start = time.perf_counter()

    patient_audio = patient_tts.synthesize(
        patient_text,
        str(audio_dir / "patient.wav")
    )

    metrics["patient_tts_seconds"] = round(
        time.perf_counter() - start, 3
    )

    start = time.perf_counter()

    recognized_text = stt.transcribe(str(patient_audio))

    metrics["stt_seconds"] = round(
        time.perf_counter() - start, 3
    )

    if not recognized_text.strip():
        raise RuntimeError("No patient speech was recognized.")

    start = time.perf_counter()

    response = llm.generate(
        recognized_text,
        system_prompt=RECEPTIONIST_PROMPT
    )

    metrics["llm_seconds"] = round(
        time.perf_counter() - start, 3
    )

    start = time.perf_counter()

    receptionist_audio = receptionist_tts.synthesize(
        response,
        str(audio_dir / "receptionist.wav")
    )

    metrics["receptionist_tts_seconds"] = round(
        time.perf_counter() - start, 3
    )

    metrics["total_pipeline_seconds"] = round(
        time.perf_counter() - pipeline_start, 3
    )

    result = {
        "session_id": session_id,
        "mode": "local_voice_exchange",
        "patient_input": patient_text,
        "recognized_text": recognized_text,
        "receptionist_response": response,
        "audio": {
            "patient": str(patient_audio.relative_to(Path.cwd())),
            "receptionist": str(
                receptionist_audio.relative_to(Path.cwd())
            )
        },
        "metrics": metrics
    }

    output = transcript_dir / f"{session_id}.json"

    output.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )

    print(json.dumps(result, indent=4))
    print(f"\nTranscript saved: {output}")

    return result


if __name__ == "__main__":
    run_voice_exchange(
        "Hello, I would like to schedule an appointment."
    )
