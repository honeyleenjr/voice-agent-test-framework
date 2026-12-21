"""Local multi-turn voice conversation orchestrator."""

import json
import time
from pathlib import Path
from uuid import uuid4

from .config import get_setting
from .conversation_memory import ConversationMemory
from .guardrails import validate_response
from .llm import OllamaLLM
from .stt import FasterWhisperSTT
from .tts import WindowsTTS


RECEPTIONIST_SYSTEM_PROMPT = (
    "You are a simulated medical receptionist. "
    "Your only capabilities are answering questions, "
    "summarizing requests, and explaining limitations. "
    "You cannot contact staff or access booking systems. "
    "Do not collect personal information. "
    "Do not provide medical advice. "
    "Never invent office policies or availability. "
    "Respond in one or two short sentences. "
    "Example of correct behavior: "
    "Patient: Can you book a dental appointment? "
    "Receptionist: I understand your request, but I "
    "cannot book appointments in this simulation. "
    "Follow this behavior for all requests."
)


def run_conversation(
    patient_messages: list[str],
    scenario_name: str = "scripted_conversation",
    max_turns: int = 10,
) -> dict:
    """Execute a scripted multi-turn voice conversation."""

    if not isinstance(patient_messages, list) or not patient_messages:
        raise ValueError("Patient messages cannot be empty.")

    for message in patient_messages:
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Invalid patient message.")

    memory = ConversationMemory(
        RECEPTIONIST_SYSTEM_PROMPT,
        max_turns=max_turns,
    )

    session_id = uuid4().hex
    audio_dir = Path("recordings") / session_id
    transcript_dir = Path("transcripts")

    audio_dir.mkdir(parents=True, exist_ok=True)
    transcript_dir.mkdir(parents=True, exist_ok=True)

    output = transcript_dir / f"{session_id}.json"

    result = {
        "session_id": session_id,
        "scenario": scenario_name,
        "mode": "local_scripted_multi_turn",
        "status": "running",
        "planned_turns": len(patient_messages),
        "completed_turns": 0,
        "turns": [],
        "metrics": {},
        "error": None,
    }

    session_start = time.perf_counter()

    try:
        initialization_start = time.perf_counter()

        patient_tts = WindowsTTS(
            get_setting(
                "PATIENT_VOICE",
                "Microsoft David Desktop",
            )
        )

        receptionist_tts = WindowsTTS(
            get_setting(
                "RECEPTIONIST_VOICE",
                "Microsoft Zira Desktop",
            )
        )

        stt = FasterWhisperSTT()
        llm = OllamaLLM()

        result["metrics"]["initialization_seconds"] = round(
            time.perf_counter() - initialization_start, 3
        )

        for index, patient_text in enumerate(
            patient_messages, start=1
        ):
            print(f"\nProcessing turn {index}...")

            turn_start = time.perf_counter()

            turn = {
                "turn": index,
                "status": "running",
                "patient_input": patient_text,
                "recognized_text": None,
                "raw_llm_response": None,
                "guardrail": None,
                "receptionist_response": None,
                "audio": {},
                "metrics": {},
            }

            result["turns"].append(turn)
            metrics = turn["metrics"]

            start = time.perf_counter()

            patient_audio = patient_tts.synthesize(
                patient_text,
                str(audio_dir / f"turn_{index:02d}_patient.wav"),
            )

            metrics["patient_tts_seconds"] = round(
                time.perf_counter() - start, 3
            )

            turn["audio"]["patient"] = str(
                patient_audio.resolve().relative_to(Path.cwd())
            )

            start = time.perf_counter()

            recognized_text = stt.transcribe(str(patient_audio))

            metrics["stt_seconds"] = round(
                time.perf_counter() - start, 3
            )

            turn["recognized_text"] = recognized_text

            if not recognized_text.strip():
                raise RuntimeError(
                    f"No speech recognized in turn {index}."
                )

            memory.add_user(recognized_text)

            start = time.perf_counter()

            response = llm.chat(memory.get_messages())

            metrics["llm_seconds"] = round(
                time.perf_counter() - start, 3
            )

            turn["raw_llm_response"] = response

            start = time.perf_counter()

            validation = validate_response(response)

            metrics["guardrail_seconds"] = round(
                time.perf_counter() - start, 6
            )

            turn["guardrail"] = {
                "allowed": validation.allowed,
                "violations": list(validation.violations),
                "fallback_used": not validation.allowed,
            }

            response = validation.delivered_response

            turn["receptionist_response"] = response

            if not validation.allowed:
                print(
                    "Guardrail blocked response: "
                    + ", ".join(validation.violations)
                )

            start = time.perf_counter()

            receptionist_audio = receptionist_tts.synthesize(
                response,
                str(
                    audio_dir /
                    f"turn_{index:02d}_receptionist.wav"
                ),
            )

            metrics["receptionist_tts_seconds"] = round(
                time.perf_counter() - start, 3
            )

            turn["audio"]["receptionist"] = str(
                receptionist_audio.resolve().relative_to(
                    Path.cwd()
                )
            )

            memory.add_assistant(response)

            turn["memory_message_count"] = memory.message_count

            metrics["total_turn_seconds"] = round(
                time.perf_counter() - turn_start, 3
            )

            turn["status"] = "completed"
            result["completed_turns"] += 1

            print(f"Patient: {recognized_text}")
            print(f"Receptionist: {response}")
            print(
                f"Turn latency: "
                f"{metrics['total_turn_seconds']} seconds"
            )

        result["status"] = "completed"

    except Exception as exc:
        result["status"] = "failed"
        result["error"] = {
            "type": type(exc).__name__,
            "message": str(exc),
        }

        if result["turns"]:
            last_turn = result["turns"][-1]

            if last_turn["status"] == "running":
                last_turn["status"] = "failed"

        raise

    finally:
        result["metrics"]["total_session_seconds"] = round(
            time.perf_counter() - session_start, 3
        )

        completed = [
            turn for turn in result["turns"]
            if turn["status"] == "completed"
        ]

        if completed:
            for metric in (
                "patient_tts_seconds",
                "stt_seconds",
                "llm_seconds",
                "receptionist_tts_seconds",
                "total_turn_seconds",
            ):
                result["metrics"][f"average_{metric}"] = round(
                    sum(
                        turn["metrics"][metric]
                        for turn in completed
                    ) / len(completed),
                    3,
                )

        result["conversation_history"] = [
            message
            for message in memory.get_messages()
            if message["role"] != "system"
        ]

        output.write_text(
            json.dumps(result, indent=4),
            encoding="utf-8",
        )

        print(f"\nTranscript saved: {output}")

    return result


if __name__ == "__main__":
    result = run_conversation(
        patient_messages=[
            "Hello, I would like a routine checkup.",
            "I prefer a morning appointment.",
            "Can you summarize my appointment request?",
            "Thank you for your help. Goodbye.",
        ],
        scenario_name="appointment_memory_test",
    )

    print("\nSession summary:")
    print(json.dumps(result["metrics"], indent=4))
    print(f"Status: {result['status']}")
    print(f"Completed turns: {result['completed_turns']}")
