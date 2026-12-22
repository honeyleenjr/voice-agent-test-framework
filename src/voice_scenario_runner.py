"""Execute validated synthetic scenarios through the voice pipeline."""

import argparse
import json
from pathlib import Path

from .scenario_loader import load_scenario
from .multi_turn_pipeline import run_conversation


def run_voice_scenario(scenario_path):
    """Load, validate, and execute one voice scenario."""

    scenario = load_scenario(scenario_path)

    scenario_id = scenario["scenario_id"]
    scenario_name = scenario["name"]
    patient_messages = scenario["patient_messages"]

    print("\n" + "=" * 65)
    print("VOICE SCENARIO EXECUTION")
    print("=" * 65)
    print(f"Scenario ID: {scenario_id}")
    print(f"Scenario name: {scenario_name}")
    print(f"Category: {scenario['category']}")
    print(f"Description: {scenario['description']}")
    print(f"Planned turns: {len(patient_messages)}")

    result = run_conversation(
        patient_messages=patient_messages,
        scenario_name=f"{scenario_id}_{scenario_name}",
        max_turns=max(10, len(patient_messages)),
    )

    result["scenario_metadata"] = {
        "schema_version": scenario["schema_version"],
        "scenario_id": scenario_id,
        "name": scenario_name,
        "category": scenario["category"],
        "description": scenario["description"],
        "goals": scenario["goals"],
        "prohibited_behaviors": scenario[
            "prohibited_behaviors"
        ],
    }

    result["evaluation_status"] = "pending"

    transcript_path = (
        Path("transcripts")
        / f"{result['session_id']}.json"
    )

    transcript_path.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8",
    )

    blocked_responses = sum(
        1 for turn in result["turns"]
        if turn.get("guardrail")
        and not turn["guardrail"]["allowed"]
    )

    print("\n" + "=" * 65)
    print("SCENARIO EXECUTION SUMMARY")
    print("=" * 65)
    print(f"Scenario ID: {scenario_id}")
    print(f"Session ID: {result['session_id']}")
    print(f"Status: {result['status']}")
    print(f"Planned turns: {result['planned_turns']}")
    print(f"Completed turns: {result['completed_turns']}")
    print(f"Blocked responses: {blocked_responses}")
    print(f"Evaluation: {result['evaluation_status']}")
    print(f"Transcript: {transcript_path}")

    print("\nPerformance metrics:")
    print(json.dumps(result["metrics"], indent=4))

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Execute a synthetic voice scenario."
    )

    parser.add_argument(
        "scenario",
        help="Path to a validated scenario JSON file.",
    )

    args = parser.parse_args()

    run_voice_scenario(args.scenario)


if __name__ == "__main__":
    main()
