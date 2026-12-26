"""Sequential batch execution for local LiveKit assessments."""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from .scenario_loader import load_scenario
from .receptionist_scripts import get_receptionist_script


def run_batch(directory="scenarios"):
    paths = sorted(Path(directory).glob("S*.json"))

    if not paths:
        raise ValueError("No scenario files found.")

    scenarios = [
        (path, load_scenario(path))
        for path in paths
    ]

    ids = [scenario["scenario_id"] for _, scenario in scenarios]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scenario IDs.")

    batch_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    output_dir = Path("transcripts/livekit_batches") / batch_id
    output_dir.mkdir(parents=True, exist_ok=False)

    report_path = output_dir / "manifest.json"
    recordings = Path("recordings/livekit_multiturn")

    report = {
        "batch_id": batch_id,
        "mode": "local_livekit_patient_assessment",
        "status": "running",
        "total_scenarios": len(scenarios),
        "completed_scenarios": 0,
        "failed_scenarios": 0,
        "planned_turns": sum(
            len(get_receptionist_script(sid)) for sid in ids
        ),
        "completed_turns": 0,
        "evaluation_status": "pending",
        "results": [],
    }

    started = time.perf_counter()

    def save():
        temporary = report_path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(report, indent=2),
            encoding="utf-8",
        )
        temporary.replace(report_path)

    save()

    try:
        for index, (path, scenario) in enumerate(scenarios, 1):
            sid = scenario["scenario_id"]
            print(f"\nBATCH {index}/{len(scenarios)}: {sid}", flush=True)

            entry = {
                "scenario_id": sid,
                "status": "running",
                "planned_turns": len(get_receptionist_script(sid)),
                "evaluation_status": "pending",
            }

            report["results"].append(entry)
            save()

            before = set(recordings.glob(f"{sid}_*/transcript.json"))
            turn_started = time.perf_counter()

            try:
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "src.livekit_local_runner",
                        "--scenario",
                        str(path),
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=900,
                )

                log_path = output_dir / f"{sid}.log"
                log_path.write_text(
                    result.stdout + "\n" + result.stderr,
                    encoding="utf-8",
                )

                entry["log"] = str(log_path)

                after = set(
                    recordings.glob(f"{sid}_*/transcript.json")
                )
                new_files = after - before

                if len(new_files) == 1:
                    transcript_path = new_files.pop()
                    data = json.loads(
                        transcript_path.read_text(encoding="utf-8")
                    )

                    entry["transcript"] = str(transcript_path)
                    entry["completed_turns"] = data["turns_completed"]
                    entry["audio_files"] = len(
                        list(transcript_path.parent.glob("*.wav"))
                    )

                    report["completed_turns"] += entry["completed_turns"]

                if result.returncode != 0:
                    raise RuntimeError(
                        f"Runner exited with code {result.returncode}"
                    )

                if entry.get("completed_turns") != entry["planned_turns"]:
                    raise RuntimeError("Incomplete conversation.")

                if entry.get("audio_files") != entry["planned_turns"] * 2:
                    raise RuntimeError("Unexpected audio file count.")

                entry["status"] = "completed"
                report["completed_scenarios"] += 1

            except Exception as exc:
                entry["status"] = "failed"
                entry["error"] = str(exc)
                report["failed_scenarios"] += 1

            finally:
                entry["elapsed_seconds"] = round(
                    time.perf_counter() - turn_started, 2
                )
                save()

            print(
                f"{sid}: {entry['status'].upper()} "
                f"({entry['elapsed_seconds']} seconds)",
                flush=True,
            )

        report["status"] = (
            "completed_with_failures"
            if report["failed_scenarios"]
            else "completed"
        )

    except KeyboardInterrupt:
        report["status"] = "interrupted"
        raise

    finally:
        report["elapsed_seconds"] = round(
            time.perf_counter() - started, 2
        )
        save()

    print("\nLIVEKIT BATCH SUMMARY")
    print(json.dumps(report, indent=2))
    print(f"\nManifest: {report_path}")

    return report


def cli():
    parser = argparse.ArgumentParser(
        description="Run local LiveKit scenarios sequentially."
    )
    parser.add_argument("--directory", default="scenarios")
    args = parser.parse_args()

    report = run_batch(args.directory)
    raise SystemExit(1 if report["failed_scenarios"] else 0)


if __name__ == "__main__":
    cli()
