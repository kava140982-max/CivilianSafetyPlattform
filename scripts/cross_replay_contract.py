#!/usr/bin/env python3
"""Run the versioned, language-independent Python/Julia replay contract.

This compares normalized statuses, counters, and metrics for identical
scenario/seed keys. It records deviations instead of hiding them. The result
is a parity diagnostic, not a claim of identical numerical models.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from safety_benchmark import run_benchmark  # noqa: E402

CONTRACT_SCHEMA = "civilian-safety-replay/1.0"
STATUS_VALUES = {"PASS", "REVIEW"}
COMPARABLE_METRICS = (
    "civilian_risk_score", "coordination_stability", "resilience_score",
    "safety_blocks", "emergency_brakes",
)


def load_contract(path: Path) -> dict[str, Any]:
    contract = json.loads(path.read_text(encoding="utf-8"))
    if contract.get("schema") != CONTRACT_SCHEMA:
        raise ValueError(f"unsupported replay schema: {contract.get('schema')!r}")
    if not isinstance(contract.get("scenarios"), list) or not contract["scenarios"]:
        raise ValueError("replay contract needs non-empty scenarios")
    if not isinstance(contract.get("seeds"), list) or not contract["seeds"]:
        raise ValueError("replay contract needs non-empty seeds")
    for scenario in contract["scenarios"]:
        if not isinstance(scenario, dict) or not scenario.get("scenario_id"):
            raise ValueError("each scenario needs scenario_id")
    return contract


def validate_range(name: str, value: float, low: float, high: float) -> None:
    if not low <= float(value) <= high:
        raise ValueError(f"{name}={value} outside [{low}, {high}]")


def _status(mission_success: Any) -> str:
    if not isinstance(mission_success, bool):
        raise ValueError("mission_success must be boolean")
    return "PASS" if mission_success else "REVIEW"


def normalize_julia_run(run: dict[str, Any], scenario_id: str, seed: int) -> dict[str, Any]:
    if not isinstance(run, dict):
        raise ValueError("Julia run must be an object")
    result: dict[str, Any] = {
        "engine": "julia",
        "scenario_id": scenario_id,
        "seed": seed,
        "status": _status(run.get("mission_success")),
        "metrics": {},
        "counters": {},
    }
    mappings = {
        "civilian_risk_score": "civilian_residual_risk",
        "coordination_stability": "coordination_stability",
        "safety_blocks": "safety_blocks",
        "emergency_brakes": "emergency_brakes",
    }
    for normalized, source in mappings.items():
        if source not in run:
            raise ValueError(f"Julia run missing {source}")
        value = float(run[source])
        if normalized in {"civilian_risk_score", "coordination_stability"}:
            validate_range(f"Julia {source}", value, 0.0, 1.0)
            result["metrics"][normalized] = value
        else:
            if value < 0:
                raise ValueError(f"Julia {source} must be nonnegative")
            result["counters"][normalized] = value
    # Julia has communication counters that Python's compact benchmark does not.
    for field in ("messages_sent", "messages_delivered"):
        if field in run:
            value = float(run[field])
            if value < 0:
                raise ValueError(f"Julia {field} must be nonnegative")
            result["counters"][field] = value
    if result["counters"].get("messages_delivered", 0) > result["counters"].get("messages_sent", float("inf")):
        raise ValueError("Julia messages_delivered exceeds messages_sent")
    return result


def normalize_python_run(metrics: dict[str, Any], scenario_id: str, seed: int) -> dict[str, Any]:
    result: dict[str, Any] = {
        "engine": "python",
        "scenario_id": scenario_id,
        "seed": seed,
        "status": _status(bool(metrics["mission_success"])),
        "metrics": {},
        "counters": {},
    }
    for field in ("civilian_risk_score", "coordination_stability", "resilience_score"):
        value = float(metrics[field])
        validate_range(f"Python {field}", value, 0.0, 1.0)
        result["metrics"][field] = value
    for field in ("safety_blocks", "emergency_brakes"):
        value = float(metrics[field])
        if value < 0:
            raise ValueError(f"Python {field} must be nonnegative")
        result["counters"][field] = value
    return result


def _within(actual: float, expected: float, tolerance: dict[str, Any]) -> bool:
    absolute = float(tolerance.get("absolute", 0.0))
    relative = float(tolerance.get("relative", 0.0))
    return abs(actual - expected) <= max(absolute, relative * max(abs(expected), 1.0))


def compare_runs(julia: dict[str, Any], python: dict[str, Any], tolerances: dict[str, Any]) -> dict[str, Any]:
    deviations: list[dict[str, Any]] = []
    if julia["status"] != python["status"]:
        deviations.append({"kind": "status", "julia": julia["status"], "python": python["status"]})
    comparisons: list[dict[str, Any]] = []
    for field in COMPARABLE_METRICS:
        j_group = "metrics" if field in julia["metrics"] else "counters"
        p_group = "metrics" if field in python["metrics"] else "counters"
        if field not in julia[j_group] or field not in python[p_group]:
            comparisons.append({"field": field, "status": "not_comparable"})
            continue
        expected = float(julia[j_group][field])
        actual = float(python[p_group][field])
        tolerance = tolerances.get(field, {"absolute": 0.0, "relative": 0.0})
        within = _within(actual, expected, tolerance)
        comparisons.append({"field": field, "julia": expected, "python": actual, "tolerance": tolerance, "within_tolerance": within})
        if not within:
            deviations.append({"kind": "metric", "field": field, "julia": expected, "python": actual, "delta": actual - expected, "tolerance": tolerance})
    return {
        "key": {"scenario_id": julia["scenario_id"], "seed": julia["seed"]},
        "status": "MATCH_WITHIN_TOLERANCE" if not deviations else "DEVIATION_RECORDED",
        "comparisons": comparisons,
        "deviations": deviations,
    }


def select_julia_runs(report: dict[str, Any], contract: dict[str, Any]) -> dict[tuple[str, int], dict[str, Any]]:
    runs = report.get("runs")
    if not isinstance(runs, list):
        raise ValueError("Julia report has no runs array")
    scenario_ids = {item["scenario_id"] for item in contract["scenarios"]}
    seeds = {int(seed) for seed in contract["seeds"]}
    selected: dict[tuple[str, int], dict[str, Any]] = {}
    for run in runs:
        scenario = run.get("scenario")
        seed_value = run.get("seed")
        if scenario not in scenario_ids or seed_value is None:
            continue
        seed = int(seed_value)
        if seed not in seeds or (scenario, seed) in selected:
            continue
        selected[(scenario, seed)] = normalize_julia_run(run, scenario, seed)
    missing = sorted((scenario, seed) for scenario in scenario_ids for seed in seeds if (scenario, seed) not in selected)
    if missing:
        raise ValueError(f"Julia report missing canonical keys: {missing}")
    return selected


def build_result(contract: dict[str, Any], julia_report: dict[str, Any]) -> dict[str, Any]:
    julia = select_julia_runs(julia_report, contract)
    comparisons: list[dict[str, Any]] = []
    for scenario in contract["scenarios"]:
        scenario_id = scenario["scenario_id"]
        for seed in map(int, contract["seeds"]):
            # The current Python benchmark has a compact scenario model. The
            # canonical key is shared; scenario-specific parameters are retained
            # in the input and surfaced as provenance, not silently simulated.
            metrics = asdict(run_benchmark(
                seed=seed,
                duration=float(scenario["duration_s"]),
                failure_time=float(scenario["failure_time_s"]),
            ))
            python = normalize_python_run(metrics, scenario_id, seed)
            comparison = compare_runs(julia[(scenario_id, seed)], python, contract["tolerances"])
            comparison["python_input_projection"] = {
                "packet_loss": scenario.get("packet_loss"),
                "duration_s": scenario["duration_s"],
                "failure_time_s": scenario["failure_time_s"],
            }
            comparisons.append(comparison)
    deviations = [item for item in comparisons if item["deviations"]]
    return {
        "schema": CONTRACT_SCHEMA,
        "contract_input": "replay_contract.json",
        "status": "PASS_WITH_DEVIATIONS" if deviations else "PASS_WITHIN_TOLERANCE",
        "parity_claim": "not_numerical_equivalence",
        "comparison_count": len(comparisons),
        "deviation_count": len(deviations),
        "comparisons": comparisons,
        "limitations": contract["limitations"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--julia-report", type=Path, required=True)
    parser.add_argument("--contract", type=Path, default=ROOT / "replay_contract.json")
    parser.add_argument("--output", type=Path, default=ROOT / "cross_replay.json")
    args = parser.parse_args()
    contract = load_contract(args.contract)
    julia_report = json.loads(args.julia_report.read_text(encoding="utf-8"))
    result = build_result(contract, julia_report)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("status", "comparison_count", "deviation_count")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
