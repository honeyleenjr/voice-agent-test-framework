import argparse
import json
from pathlib import Path
from uuid import uuid4


def run_scenario(scenario_path):
    scenario = json.loads(
        Path(scenario_path).read_text(encoding="utf-8-sig")
    )
    patient = scenario["synthetic_patient"]

    conversation = [
        {"role": "agent", "text": "Hello! How can I help you today?"},
        {"role": "caller", "text": patient["reason_for_call"]},
        {"role": "agent", "text": "This is a simulation. I cannot check real appointment availability."}
    ]

    result = {
        "mode": "offline_mock",
        "scenario": scenario["name"],
        "goals": scenario["goals"],
        "conversation": conversation
    }

    folder = Path("transcripts")
    folder.mkdir(exist_ok=True)

    output = folder / f"{uuid4().hex}.json"
    output.write_text(json.dumps(result, indent=4), encoding="utf-8")

    print(json.dumps(result, indent=4))
    print(f"\nTranscript saved: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario")
    args = parser.parse_args()
    run_scenario(args.scenario)
