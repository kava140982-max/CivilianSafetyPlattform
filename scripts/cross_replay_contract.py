#!/usr/bin/env python3
"""Validate the shared, language-independent replay contract.

This is deliberately a contract-parity check, not a claim that Python and
Julia implement identical numerical models. Exact numerical parity requires a
shared scenario engine and is therefore reported separately as future work.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from safety_benchmark import run_benchmark  # noqa: E402

SCENARIOS = ("normal", "network_partition", "dynamic_crowd")


def validate_range(name: str, value: float, low: float, high: float) -> None:
    if not low <= float(value) <= high:
        raise ValueError(f"{name}={value} outside [{low}, {high}]")


def validate_julia_report(path: Path) -> list[dict[str, object]]:
    report = json.loads(path.read_text(encoding="utf-8"))
    runs = report.get("runs")
    if not isinstance(runs, list):
        raise ValueError("Julia report has no runs array")
    selected = []
    for scenario in SCENARIOS:
        candidates = [run for run in runs if run.get("scenario") == scenario]
        if not candidates:
            raise ValueError(f"Julia report missing scenario: {scenario}")
        run = candidates[0]
        validate_range("civilian_residual_risk", run["civilian_residual_risk"], 0.0, 1.0)
        validate_range("coordination_stability", run["coordination_stability"], 0.0, 1.0)
        if not isinstance(run.get("mission_success"), bool):
            raise ValueError("Julia mission_success must be boolean")
        for field in ("safety_blocks", "emergency_brakes", "messages_sent", "messages_delivered"):
            if float(run[field]) < 0:
                raise ValueError(f"Julia {field} must be nonnegative")
        if float(run["messages_delivered"]) > float(run["messages_sent"]):
            raise ValueError("Julia messages_delivered exceeds messages_sent")
        selected.append({"scenario": scenario, "seed": run.get("seed"), "status": "CONTRACT_VALID"})
    return selected


def validate_python_replays(seeds: list[int]) -> list[dict[str, object]]:
    selected = []
    for seed in seeds[:3]:
        metrics = run_benchmark(seed=seed)
        payload = asdict(metrics)
        validate_range("civilian_risk_score", payload["civilian_risk_score"], 0.0, 1.0)
        validate_range("coordination_stability", payload["coordination_stability"], 0.0, 1.0)
        validate_range("resilience_score", payload["resilience_score"], 0.0, 1.0)
        for field in ("emergency_brakes", "safety_blocks"):
            if int(payload[field]) < 0:
                raise ValueError(f"Python {field} must be nonnegative")
        selected.append({"seed": seed, "status": "CONTRACT_VALID"})
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--julia-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "cross_replay.json")
    parser.add_argument("--python-seeds", default="1,2,3")
    args = parser.parse_args()
    seeds = [int(value) for value in args.python_seeds.split(",")]
    if len(seeds) < 3:
        parser.error("at least three Python seeds are required")
    result = {
        "contract": "shared safety replay invariants",
        "not_a_claim": "not numerical equivalence of the Python and Julia models",
        "scenarios": list(SCENARIOS),
        "julia": validate_julia_report(args.julia_report),
        "python": validate_python_replays(seeds),
        "status": "PASS",
    }
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
