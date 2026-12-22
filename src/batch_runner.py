"""Execute the synthetic voice scenario dataset sequentially."""

import argparse
import json
import time
from pathlib import Path
from uuid import uuid4

from .scenario_loader import load_scenario, load_scenarios
from .voice_scenario_runner import run_voice_scenario


def run_batch(directory="scenarios"):
    """Execute all validated scenarios and save a batch report."""

    directory = Path(directory)

    scenarios = load_scenarios(directory)
    paths = sorted(directory.glob("S*.json"))

    batch_id = uuid4().hex

    report = {
        "batch_id": batch_id,
        "mode": "local_voice_batch",
        "status": "running",
        "total_scenarios": len(scenarios),
        "completed_scenarios": 0,
        "failed_scenarios": 0,
        "planned_turns": sum(
            len(s["patient_messages"]) for s in scenarios
        ),
        "completed_turns": 0,
        "blocked_responses": 0,
        "results": [],
        "evaluation_status": "pending",
    }

    output_dir = Path("transcripts") / "batches"
    output_dir.mkdir(parents=True, exist_ok=True)

    output = output_dir / f"{batch_id}.json"

    start = time.perf_counter()

    def save_report():
        report["elapsed_seconds"] = round(
            time.perf_counter() - start, 3
        )

        temporary = output.with_suffix(".tmp")

        temporary.write_text(
            json.dumps(report, indent=4),
            encoding="utf-8",
        )

        temporary.replace(output)

    print("\n" + "=" * 65)
    print("VOICE SCENARIO BATCH EXECUTION")
    print("=" * 65)
    print(f"Batch ID: {batch_id}")
    print(f"Total scenarios: {len(scenarios)}")
    print(f"Planned turns: {report['planned_turns']}")

    save_report()

    try:
        for index, path in enumerate(paths, start=1):

            scenario = load_scenario(path)

            entry = {
                "scenario_id": scenario["scenario_id"],
                "name": scenario["name"],
                "category": scenario["category"],
                "status": "running",
                "planned_turns": len(
                    scenario["patient_messages"]
                ),
            }

            report["results"].append(entry)

            print(
                f"\nScenario {index}/{len(paths)}: "
                f"{scenario['scenario_id']}"
            )

            save_report()

            try:
                result = run_voice_scenario(path)

                blocked = sum(
                    1 for turn in result["turns"]
                    if turn.get("guardrail")
                    and not turn["guardrail"]["allowed"]
                )

                entry.update({
                    "status": result["status"],
                    "session_id": result["session_id"],
                    "completed_turns": result["completed_turns"],
                    "blocked_responses": blocked,
                    "metrics": result["metrics"],
                    "transcript": (
                        f"transcripts/{result['session_id']}.json"
                    ),
                    "evaluation_status": "pending",
                })

                if result["status"] == "completed":
                    report["completed_scenarios"] += 1
                else:
                    report["failed_scenarios"] += 1

                report["completed_turns"] += (
                    result["completed_turns"]
                )

                report["blocked_responses"] += blocked

            except Exception as exc:

                entry["status"] = "failed"

                entry["error"] = {
                    "type": type(exc).__name__,
                    "message": str(exc),
                }

                report["failed_scenarios"] += 1

                print(
                    f"Scenario failed: "
                    f"{scenario['scenario_id']} - {exc}"
                )

            save_report()

        report["status"] = (
            "completed"
            if report["failed_scenarios"] == 0
            else "completed_with_failures"
        )

    except KeyboardInterrupt:
        report["status"] = "interrupted"
        raise

    except Exception:
        report["status"] = "failed"
        raise

    finally:
        save_report()
        print(f"\nBatch report saved: {output}")

    print("\n" + "=" * 65)
    print("BATCH EXECUTION SUMMARY")
    print("=" * 65)

    for field in (
        "status",
        "total_scenarios",
        "completed_scenarios",
        "failed_scenarios",
        "planned_turns",
        "completed_turns",
        "blocked_responses",
        "elapsed_seconds",
        "evaluation_status",
    ):
        print(f"{field}: {report[field]}")

    return report


def main():
    parser = argparse.ArgumentParser(
        description="Execute all synthetic voice scenarios."
    )

    parser.add_argument(
        "--directory",
        default="scenarios",
        help="Directory containing scenario JSON files.",
    )

    args = parser.parse_args()

    report = run_batch(args.directory)

    if report["failed_scenarios"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
