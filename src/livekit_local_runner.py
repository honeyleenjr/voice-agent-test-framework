"""Multi-turn local LiveKit voice integration test."""

import argparse
import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from .agent import (
    create_patient_agent,
    create_agent_session,
)
from .scenario_loader import load_scenario
from .receptionist_scripts import get_receptionist_script
from .local_audio_harness import (
    LocalAudioInput,
    LocalAudioOutput,
)
from .tts import WindowsTTS


async def main(
    scenario_path="scenarios/S001_routine_appointment.json",
):
    scenario = load_scenario(scenario_path)
    scenario_id = scenario["scenario_id"]
    receptionist_turns = get_receptionist_script(scenario_id)


    print("=" * 65)
    print("LIVEKIT MULTI-TURN VOICE CONVERSATION")
    print("=" * 65)

    run_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    directory = Path(
        f"recordings/livekit_multiturn/{scenario_id}_{run_id}"
    )

    directory.mkdir(
        parents=True,
        exist_ok=True,
    )


    provider = WindowsTTS()

    agent = create_patient_agent(scenario)
    session = create_agent_session(scenario=scenario)

    audio_input = LocalAudioInput()
    audio_output = LocalAudioOutput(directory)

    session.input.audio = audio_input
    session.output.audio = audio_output

    transcript = []
    turns = []
    assistant_messages = asyncio.Queue()

    @session.on("user_input_transcribed")
    def on_transcription(event):

        if event.is_final:

            print(
                "RECEPTIONIST:",
                event.transcript,
            )

            transcript.append({
                "role": "receptionist",
                "text": event.transcript,
                "timestamp": time.time(),
            })

    @session.on("conversation_item_added")
    def on_conversation(event):

        item = event.item

        if (
            item.type == "message"
            and item.role == "assistant"
            and item.text_content
        ):

            print("PATIENT:", item.text_content)

            transcript.append({
                "role": "patient",
                "text": item.text_content,
                "timestamp": time.time(),
            })

            assistant_messages.put_nowait(
                item.text_content
            )

    try:

        await session.start(agent=agent)

        print("PASS: AgentSession started.")

        for index, text in enumerate(
            receptionist_turns,
            start=1,
        ):

            print("\n" + "-" * 65)
            print(
                f"TURN {index}/{len(receptionist_turns)}"
            )
            print("-" * 65)

            receptionist_audio = directory / (
                f"receptionist_{index:03d}.wav"
            )

            await asyncio.to_thread(
                provider.synthesize,
                text,
                str(receptionist_audio),
            )

            started = time.perf_counter()

            await audio_input.feed_wav(
                receptionist_audio
            )

            patient_audio = (
                await audio_output.wait_for_audio(
                    timeout=180
                )
            )

            patient_text = await asyncio.wait_for(
                assistant_messages.get(),
                timeout=30,
            )

            elapsed = round(
                time.perf_counter() - started,
                2,
            )

            assert patient_audio.exists()
            assert patient_audio.stat().st_size > 44
            assert patient_text.strip()

            turns.append({
                "turn": index,
                "receptionist_input": text,
                "patient_response": patient_text,
                "receptionist_audio": str(
                    receptionist_audio
                ),
                "patient_audio": str(patient_audio),
                "elapsed_seconds": elapsed,
            })

            print(f"PASS: Turn {index} captured.")
            print(f"Elapsed: {elapsed} seconds")

            await asyncio.sleep(1)

            if (
                not assistant_messages.empty()
                or not audio_output.completed.empty()
            ):
                raise RuntimeError(
                    "Unexpected additional patient response."
                )

    finally:

        await audio_input.close()

        try:
            await session.aclose()
        finally:

            transcript_path = (
                directory / "transcript.json"
            )

            with transcript_path.open(
                "w",
                encoding="utf-8",
            ) as file:

                json.dump(
                    {
                        "scenario_id": scenario_id,
                        "scenario_name": scenario["name"],
                        "turns_planned": len(receptionist_turns),
                        "evaluation_status": "pending",
                        "run_id": run_id,
                        "turns_completed": len(turns),
                        "turns": turns,
                        "transcript": transcript,
                    },
                    file,
                    indent=2,
                    ensure_ascii=False,
                )

            print("\nTranscript:", transcript_path)

    print("\n" + "=" * 65)
    print("MULTI-TURN TEST SUMMARY")
    print("=" * 65)
    print(
        f"Turns completed: "
        f"{len(turns)}/{len(receptionist_turns)}"
    )
    print("Audio files:", len(list(directory.glob("*.wav"))))
    print("PASS: Session closed.")
    print("MULTI-TURN VOICE TEST COMPLETE")


def cli():
    parser = argparse.ArgumentParser(
        description="Run a controlled LiveKit patient conversation."
    )

    parser.add_argument(
        "--scenario",
        default="scenarios/S001_routine_appointment.json",
        help="Path to a synthetic scenario JSON file.",
    )

    args = parser.parse_args()
    asyncio.run(main(args.scenario))


if __name__ == "__main__":
    cli()
