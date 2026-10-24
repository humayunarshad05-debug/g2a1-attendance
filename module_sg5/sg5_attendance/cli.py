"""Portable command-line demonstrations, replay, generation, and Week 5 evaluation."""
from __future__ import annotations
# CHANGE NOTES (2026-10-05): Portable replay outputs (line 17); Runnable commands (line 39).

import argparse
from pathlib import Path
import sys

from .engine import AttendanceEngine
from .evaluation import run_experiments
from .io import load_config, load_observations, load_roster, load_session, write_attendance
from .models import InputError
from .synthetic import generate_dataset

ROOT = Path(__file__).resolve().parent.parent


def replay(config: Path, roster: Path, session_path: Path, observations: Path, output: Path, verbose: bool = False) -> list[dict]:
    session = load_session(session_path)
    engine = AttendanceEngine(session["session_id"], load_roster(roster), load_config(config))
    events = []
    for observation in load_observations(observations):
        event = engine.update(observation)
        if event is not None:
            event["data_provenance"] = session["data_provenance"]
            events.append(event)
            if verbose:
                print(f"PRESENT {event['student_id']} at {event['decision_timestamp_seconds']:.3f}s "
                      f"({event['evidence']['observation_count']} observations)")
    records = engine.close(session["end_seconds"])
    for record in records:
        record["data_provenance"] = session["data_provenance"]
    write_attendance(output, records, events, dict(engine.statistics))
    print("Session:", session["session_id"], "| provenance:", session["data_provenance"])
    print("Final:", ", ".join(f"{record['student_id']}={record['status']}" for record in records))
    print("Outputs:", output.resolve())
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SG-5 attendance decision module; bundled inputs are synthetic")
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="Regenerate deterministic synthetic fixtures")
    generate.add_argument("--output", type=Path, default=ROOT / "data")
    evaluate = commands.add_parser("evaluate", help="Compare rules and select a candidate on development data")
    evaluate.add_argument("--data", type=Path, default=ROOT / "data")
    evaluate.add_argument("--configs", type=Path, default=ROOT / "configs" / "experiments")
    evaluate.add_argument("--output", type=Path, default=ROOT / "results" / "week5")
    demo = commands.add_parser("demo", help="Run a labelled mock attendance demonstration")
    demo.add_argument("--config", type=Path, default=ROOT / "configs" / "recommended.json")
    demo.add_argument("--scenario", default="brief_false_burst_100")
    demo.add_argument("--output", type=Path, default=ROOT / "results" / "demo")
    replay_parser = commands.add_parser("replay", help="Replay your own V1 observations without ground-truth labels")
    for field in ("config", "roster", "session", "observations", "output"):
        replay_parser.add_argument(f"--{field}", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            manifest = generate_dataset(args.output)
            print(f"Generated {len(manifest['cases'])} synthetic sessions in {args.output.resolve()}")
        elif args.command == "evaluate":
            summary = run_experiments(args.data, args.configs, args.output)
            print("Data provenance: synthetic; development-host timing only")
            print("Selected Week 6 candidate:", summary["selected_configuration"]["name"])
            print("Report:", (args.output / "week5_report.md").resolve())
        elif args.command == "demo":
            if "/" in args.scenario or "\\" in args.scenario or args.scenario in (".", ".."):
                raise InputError("scenario must be a bundled development case folder name")
            case = ROOT / "data" / "development" / args.scenario
            replay(args.config, ROOT / "data" / "roster.json", case / "session.json", case / "observations.jsonl", args.output, True)
        else:
            replay(args.config, args.roster, args.session, args.observations, args.output, True)
    except (InputError, OSError, KeyError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    return 0
