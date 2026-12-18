#!/usr/bin/env python3
"""Compare normalized traces and classify reproducible deviations."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys
from typing import Any, Callable, Mapping

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.trace_contract import normalize_trace

DEVIATION_SCHEMA = "civilian-safety-deviation/1.0"
DEFAULT_TOLERANCE = {"absolute": 0.000001, "relative": 0.000001}

FLOAT_FIELDS = {"time_s"}
RISK_FIELDS = {"civilian_risk", "coordination_risk", "aggregate_risk"}
STRUCTURAL_FIELDS = {
    "status", "active_agents", "failed_agents", "safety_blocks", "emergency_brakes",
    "candidate_count", "solver_status", "communication_counters",
}


def _within(actual: float, expected: float, tolerance: Mapping[str, Any]) -> bool:
    absolute = float(tolerance.get("absolute", 0.0))
    relative = float(tolerance.get("relative", 0.0))
    return abs(actual - expected) <= max(absolute, relative * max(abs(expected), 1.0))


def _classification(field: str, left: Any, right: Any) -> str:
    if field == "time_s":
        return "zeitmodell"
    if field == "communication_counters":
        return "kommunikation"
    if field == "failed_agents":
        return "failure_injection"
    if field == "active_agents":
        return "sortierung" if set(left) == set(right) else "safety_semantik"
    if field in RISK_FIELDS or field == "time_s":
        return "numerisch"
    if field in {"safety_blocks", "emergency_brakes", "candidate_count", "solver_status", "status"}:
        return "safety_semantik"
    return "offen"


def _tolerance_for(field: str, tolerances: Mapping[str, Any]) -> dict[str, float]:
    if field in RISK_FIELDS:
        value = tolerances.get("risk_values", DEFAULT_TOLERANCE)
    elif field == "time_s":
        value = tolerances.get("time_s", DEFAULT_TOLERANCE)
    else:
        value = tolerances.get("counters", {"absolute": 0.0, "relative": 0.0})
    return {"absolute": float(value.get("absolute", 0.0)), "relative": float(value.get("relative", 0.0))}


def _field_items(step: Mapping[str, Any]) -> list[tuple[str, Any]]:
    items: list[tuple[str, Any]] = []
    for field in ("time_s", "status", "failed_agents", "active_agents", "safety_blocks", "emergency_brakes", "candidate_count", "solver_status"):
        items.append((field, step[field]))
    for field in ("civilian_risk", "coordination_risk", "aggregate_risk"):
        items.append((f"risk_values.{field}", step["risk_values"][field]))
    items.append(("communication_counters", step["communication_counters"]))
    return items


def _compare_field(field: str, left: Any, right: Any, tolerances: Mapping[str, Any]) -> dict[str, Any] | None:
    base = {"field": field, "left": left, "right": right}
    if field.startswith("risk_values.") or field == "time_s":
        tolerance = _tolerance_for(field.rsplit(".", 1)[-1], tolerances)
        within = _within(float(left), float(right), tolerance)
        if within:
            return None
        base.update({"delta": float(left) - float(right), "tolerance": tolerance})
    elif left == right:
        return None
    base["classification"] = _classification(field.rsplit(".", 1)[-1], left, right)
    return base


def compare_traces(
    left: Mapping[str, Any],
    right: Mapping[str, Any],
    tolerances: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a deterministic D3 report; a deviation is never silently discarded."""
    tolerances = tolerances or {}
    left_trace = normalize_trace(left)
    right_trace = normalize_trace(right)
    deviations: list[dict[str, Any]] = []
    if left_trace["scenario_id"] != right_trace["scenario_id"]:
        deviations.append({"step": None, "field": "scenario_id", "left": left_trace["scenario_id"], "right": right_trace["scenario_id"], "classification": "offen"})
    if left_trace["seed"] != right_trace["seed"]:
        deviations.append({"step": None, "field": "seed", "left": left_trace["seed"], "right": right_trace["seed"], "classification": "offen"})
    max_steps = max(len(left_trace["steps"]), len(right_trace["steps"]))
    for index in range(max_steps):
        if index >= len(left_trace["steps"]) or index >= len(right_trace["steps"]):
            deviations.append({
                "step": index,
                "field": "steps",
                "left": index < len(left_trace["steps"]),
                "right": index < len(right_trace["steps"]),
                "classification": "zeitmodell",
            })
            continue
        left_step = left_trace["steps"][index]
        right_step = right_trace["steps"][index]
        if left_step["step"] != right_step["step"]:
            deviations.append({"step": index, "field": "step", "left": left_step["step"], "right": right_step["step"], "classification": "zeitmodell"})
        for field, left_value in _field_items(left_step):
            right_value = right_step[field.split(".", 1)[0]] if "." not in field else right_step["risk_values"][field.rsplit(".", 1)[1]]
            deviation = _compare_field(field, left_value, right_value, tolerances)
            if deviation is not None:
                deviation["step"] = index
                deviations.append(deviation)
    first = min(deviations, key=lambda item: (item["step"] is not None, item["step"] if item["step"] is not None else -1, item["field"])) if deviations else None
    return {
        "schema": DEVIATION_SCHEMA,
        "status": "DEVIATION_RECORDED" if deviations else "MATCH_WITHIN_TOLERANCE",
        "parity_claim": "none",
        "trace_key": {"scenario_id": left_trace["scenario_id"], "seed": left_trace["seed"]},
        "first_deviation": first,
        "deviation_count": len(deviations),
        "deviations": deviations,
        "tolerances": tolerances,
    }


def minimize_scenario(
    scenario: Mapping[str, Any],
    reproduces: Callable[[Mapping[str, Any]], bool],
) -> dict[str, Any]:
    """Greedily remove events and agents while preserving a supplied deviation predicate."""
    candidate = copy.deepcopy(dict(scenario))
    if not reproduces(candidate):
        raise ValueError("scenario does not reproduce the supplied deviation")
    changed = True
    while changed:
        changed = False
        events = candidate.get("failure_events", [])
        for index in range(len(events) - 1, -1, -1):
            trial = copy.deepcopy(candidate)
            del trial["failure_events"][index]
            if reproduces(trial):
                candidate = trial
                changed = True
        agents = candidate.get("initial_state", {}).get("agents", [])
        if len(agents) > 1:
            for index in range(len(agents) - 1, -1, -1):
                trial = copy.deepcopy(candidate)
                removed = trial["initial_state"]["agents"].pop(index)["agent_id"]
                trial["failure_events"] = [event for event in trial.get("failure_events", []) if event["agent_id"] != removed]
                if reproduces(trial):
                    candidate = trial
                    changed = True
    return candidate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", type=Path, required=True)
    parser.add_argument("--right", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    left = json.loads(args.left.read_text(encoding="utf-8"))
    right = json.loads(args.right.read_text(encoding="utf-8"))
    result = compare_traces(left, right)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("status", "deviation_count")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
