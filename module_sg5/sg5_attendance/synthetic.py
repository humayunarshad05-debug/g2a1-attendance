"""Generate deterministic, labelled synthetic attendance sessions without face images."""
from __future__ import annotations
# CHANGE NOTES (2026-10-05): Labelled scenario families (line 23); LF-stable reproducible corpus and hashes (line 133).

import hashlib
import json
from pathlib import Path
import random
from typing import Any

from .io import write_json, write_text_lf

ROSTER = [f"S{number:03d}" for number in range(1, 7)]
SCENARIOS = (
    "clean", "isolated_false_match", "brief_false_burst", "persistent_wrong_identity",
    "short_visit", "low_confidence", "occlusion_reentry", "identity_switch",
    "intermittent_identity_noise", "cached_identity", "duplicate_observation",
    "unknown_visitor", "simultaneous_students", "reentry_after_confirmation",
    "expired_evidence", "quality_rejection", "fragmented_tracks", "empty_session",
    "unknown_interruption", "high_frame_rate",
)


def make_case(scenario: str, seed: int, split: str) -> dict[str, Any]:
    """Truth is scenario-defined, never derived from the attendance rule."""
    rng = random.Random(seed)
    session_id = f"{split}-{scenario}-{seed}"
    observations: list[dict[str, Any]] = []
    present: set[str] = set()
    serial = 0
    confidence_offset = rng.uniform(-0.015, 0.015)

    def add(student: str, times: list[float], track: str = "T1", confidence: float = 0.92,
            quality: bool = True, fresh: bool = True) -> None:
        nonlocal serial
        for timestamp in times:
            serial += 1
            observations.append({
                "schema_version": "1.0", "session_id": session_id,
                "observation_id": f"O{serial:05d}", "timestamp_seconds": round(timestamp, 6),
                "track_id": track, "student_id": student,
                "confidence": round(max(0, min(1, confidence + confidence_offset + rng.uniform(-0.015, 0.015))), 6),
                "is_fresh": fresh, "quality_valid": quality,
            })

    regular = [round(index * 0.4, 6) for index in range(10)]
    if scenario in ("clean", "isolated_false_match", "brief_false_burst", "quality_rejection"):
        present.add("S001")
        add("S001", regular)
        if scenario == "isolated_false_match":
            add("S006", [1.0], "T2")
        elif scenario == "brief_false_burst":
            add("S006", [1.0, 1.3, 1.6], "T2")
        elif scenario == "quality_rejection":
            add("S006", regular, "T2", quality=False)
    elif scenario == "persistent_wrong_identity":
        present.add("S001")
        add("S006", regular)
    elif scenario == "short_visit":
        present.add("S001")
        add("S001", [0.0, 0.4, 0.8])
    elif scenario == "low_confidence":
        present.add("S001")
        add("S001", regular, confidence=0.66)
    elif scenario == "occlusion_reentry":
        present.add("S001")
        add("S001", [0.0, 0.4])
        add("S001", [4.0 + timestamp for timestamp in regular], "T2")
    elif scenario == "identity_switch":
        present.add("S001")
        add("S006", [0.0])
        add("S001", [0.4 + timestamp for timestamp in regular])
    elif scenario == "intermittent_identity_noise":
        present.add("S001")
        for index in range(15):
            add("S006" if index % 4 == 3 else "S001", [index * 0.4])
    elif scenario == "cached_identity":
        add("S006", [0.0])
        add("S006", [index * 0.4 for index in range(1, 12)], fresh=False)
    elif scenario == "duplicate_observation":
        add("S006", [0.0])
        original = observations[0]
        for index in range(1, 12):
            observations.append({**original, "timestamp_seconds": index * 0.4})
    elif scenario == "unknown_visitor":
        add("UNKNOWN", regular, confidence=0.0)
    elif scenario == "simultaneous_students":
        present.update(("S001", "S002", "S003"))
        for number, student in enumerate(sorted(present), 1):
            add(student, regular, f"T{number}")
    elif scenario == "reentry_after_confirmation":
        present.add("S001")
        add("S001", regular)
        add("S001", [8.0 + timestamp for timestamp in regular], "T2")
    elif scenario == "expired_evidence":
        present.add("S001")
        add("S001", [0.0, 0.4, 10.0])
    elif scenario == "fragmented_tracks":
        present.add("S001")
        for index in range(5):
            add("S001", [index * 0.8, index * 0.8 + 0.4], f"T{index}")
    elif scenario == "empty_session":
        pass
    elif scenario == "unknown_interruption":
        present.add("S001")
        for index in range(13):
            add("UNKNOWN" if index in (3, 4) else "S001", [index * 0.4])
    elif scenario == "high_frame_rate":
        present.add("S001")
        add("S001", [index * 0.04 for index in range(90)])
        add("S006", [index * 0.01 for index in range(12)], "T2")
    else:
        raise ValueError(f"Unknown scenario: {scenario}")
    observations.sort(key=lambda item: (item["timestamp_seconds"], item["track_id"]))
    first_true: dict[str, float | None] = {}
    for student in sorted(present):
        times = [item["timestamp_seconds"] for item in observations
                 if item["student_id"] == student and item["is_fresh"] and item["quality_valid"]]
        first_true[student] = min(times) if times else None
    end = max((item["timestamp_seconds"] for item in observations), default=0) + 1.0
    return {
        "session": {"session_id": session_id, "end_seconds": end, "data_provenance": "synthetic"},
        "truth": {"present_student_ids": sorted(present), "first_true_observation_seconds": first_true,
                  "scenario": scenario, "seed": seed, "split": split,
                  "label_source": "hand-defined synthetic scenario"},
        "observations": observations,
    }


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate_dataset(directory: Path) -> dict[str, Any]:
    """Development and holdout use disjoint seeds but share scenario families."""
    directory.mkdir(parents=True, exist_ok=True)
    write_json(directory / "roster.json", {"student_ids": ROSTER})
    cases = []
    for split, seeds in (("development", range(100, 104)), ("holdout", range(1000, 1002))):
        for scenario in SCENARIOS:
            for seed in seeds:
                case = make_case(scenario, seed, split)
                case_directory = directory / split / f"{scenario}_{seed}"
                write_json(case_directory / "session.json", case["session"])
                write_json(case_directory / "truth.json", case["truth"])
                observations_path = case_directory / "observations.jsonl"
                write_text_lf(observations_path,
                              "".join(json.dumps(item, sort_keys=True, allow_nan=False) + "\n"
                                      for item in case["observations"]))
                relative = case_directory.relative_to(directory).as_posix()
                cases.append({"path": relative, "split": split, "scenario": scenario, "seed": seed,
                              "observation_count": len(case["observations"]),
                              "sha256": {name: sha256(case_directory / name)
                                         for name in ("session.json", "truth.json", "observations.jsonl")}})
    manifest = {
        "generator_version": "1.0", "data_provenance": "synthetic", "roster_sha256": sha256(directory / "roster.json"),
        "scenario_families": list(SCENARIOS), "cases": cases,
        "limitations": "Seed-separated holdout from the same generator; no claim of real classroom generalization.",
    }
    write_json(directory / "manifest.json", manifest)
    return manifest
