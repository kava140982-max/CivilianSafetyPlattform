#!/usr/bin/env python3
"""Validate and normalize the language-independent civilian safety trace contract."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
TRACE_SCHEMA = "civilian-safety-trace/1.0"
ENGINE_VALUES = {"python", "julia"}
STATUS_VALUES = {"RUNNING", "PASS", "REVIEW", "FAILED", "BLOCKED"}
SOLVER_STATUS_VALUES = {
    "NOT_APPLICABLE", "OPTIMAL", "FEASIBLE", "INFEASIBLE", "UNKNOWN", "ERROR"
}
REQUIRED_STEP_FIELDS = (
    "step", "time_s", "status", "active_agents", "failed_agents",
    "safety_blocks", "emergency_brakes", "candidate_count", "solver_status",
    "risk_values", "communication_counters",
)
REQUIRED_RISK_VALUES = ("civilian_risk", "coordination_risk", "aggregate_risk")
REQUIRED_COMMUNICATION_COUNTERS = ("sent", "delivered", "dropped", "pending")


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a JSON number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{field} must be finite")
    return number


def _require_mapping(value: Any, field: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} must be an object")
    return value


def _require_fields(value: Mapping[str, Any], fields: tuple[str, ...], field: str) -> None:
    missing = [name for name in fields if name not in value]
    if missing:
        raise ValueError(f"{field} missing required fields: {', '.join(missing)}")


def load_contract(path: Path = ROOT / "trace_contract.json") -> dict[str, Any]:
    contract = json.loads(path.read_text(encoding="utf-8"))
    if contract.get("schema") != TRACE_SCHEMA:
        raise ValueError(f"unsupported trace schema: {contract.get('schema')!r}")
    if contract.get("contract_version") != 1:
        raise ValueError("unsupported trace contract version")
    return contract


def _validate_counter_map(values: Any, field: str) -> dict[str, int]:
    values = _require_mapping(values, field)
    _require_fields(values, REQUIRED_COMMUNICATION_COUNTERS, field)
    result: dict[str, int] = {}
    for name in REQUIRED_COMMUNICATION_COUNTERS:
        value = values[name]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{field}.{name} must be a nonnegative integer")
        result[name] = value
    if result["delivered"] + result["dropped"] > result["sent"]:
        raise ValueError(f"{field}: delivered + dropped exceeds sent")
    return result


def _validate_step(step: Any, index: int) -> dict[str, Any]:
    step = _require_mapping(step, f"steps[{index}]")
    _require_fields(step, REQUIRED_STEP_FIELDS, f"steps[{index}]")
    number = step["step"]
    if isinstance(number, bool) or not isinstance(number, int) or number < 0:
        raise ValueError(f"steps[{index}].step must be a nonnegative integer")
    time_s = _finite_number(step["time_s"], f"steps[{index}].time_s")
    if time_s < 0:
        raise ValueError(f"steps[{index}].time_s must be nonnegative")
    status = step["status"]
    if status not in STATUS_VALUES:
        raise ValueError(f"steps[{index}].status has unsupported value {status!r}")
    for field in ("active_agents", "failed_agents"):
        values = step[field]
        if not isinstance(values, list) or any(
            isinstance(item, bool) or not isinstance(item, int) or item < 0 for item in values
        ):
            raise ValueError(f"steps[{index}].{field} must be a list of nonnegative integers")
        if len(values) != len(set(values)) or values != sorted(values):
            raise ValueError(f"steps[{index}].{field} must be unique and sorted")
    if set(step["active_agents"]) & set(step["failed_agents"]):
        raise ValueError(f"steps[{index}] agent cannot be active and failed")
    for field in ("safety_blocks", "emergency_brakes", "candidate_count"):
        value = step[field]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"steps[{index}].{field} must be a nonnegative integer")
    if step["solver_status"] not in SOLVER_STATUS_VALUES:
        raise ValueError(f"steps[{index}].solver_status has unsupported value")
    risks = _require_mapping(step["risk_values"], f"steps[{index}].risk_values")
    _require_fields(risks, REQUIRED_RISK_VALUES, f"steps[{index}].risk_values")
    normalized_risks = {
        name: _finite_number(risks[name], f"steps[{index}].risk_values.{name}")
        for name in REQUIRED_RISK_VALUES
    }
    if any(value < 0 or value > 1 for value in normalized_risks.values()):
        raise ValueError(f"steps[{index}].risk_values must be within [0, 1]")
    return {
        "step": number,
        "time_s": round(time_s, 6),
        "status": status,
        "active_agents": list(step["active_agents"]),
        "failed_agents": list(step["failed_agents"]),
        "safety_blocks": step["safety_blocks"],
        "emergency_brakes": step["emergency_brakes"],
        "candidate_count": step["candidate_count"],
        "solver_status": step["solver_status"],
        "risk_values": {name: round(normalized_risks[name], 6) for name in REQUIRED_RISK_VALUES},
        "communication_counters": _validate_counter_map(
            step["communication_counters"], f"steps[{index}].communication_counters"
        ),
    }


def validate_trace(trace: Mapping[str, Any], contract: Mapping[str, Any] | None = None) -> list[str]:
    """Return validation errors; callers must treat any error as a failed trace."""
    errors: list[str] = []
    try:
        _require_fields(trace, ("schema", "scenario_id", "seed", "engine", "steps"), "trace")
        if trace["schema"] != TRACE_SCHEMA:
            raise ValueError(f"trace.schema must be {TRACE_SCHEMA!r}")
        if not isinstance(trace["scenario_id"], str) or not trace["scenario_id"]:
            raise ValueError("trace.scenario_id must be a non-empty string")
        if isinstance(trace["seed"], bool) or not isinstance(trace["seed"], int):
            raise ValueError("trace.seed must be an integer")
        if trace["engine"] not in ENGINE_VALUES:
            raise ValueError("trace.engine must be 'python' or 'julia'")
        steps = trace["steps"]
        if not isinstance(steps, list) or not steps:
            raise ValueError("trace.steps must be a non-empty list")
        normalized = [_validate_step(step, index) for index, step in enumerate(steps)]
        keys = [(step["step"], step["time_s"]) for step in normalized]
        if keys != sorted(keys) or len({step["step"] for step in normalized}) != len(normalized):
            raise ValueError("trace.steps must be ordered by unique step")
    except (TypeError, ValueError) as error:
        errors.append(str(error))
    return errors


def normalize_trace(trace: Mapping[str, Any]) -> dict[str, Any]:
    errors = validate_trace(trace)
    if errors:
        raise ValueError("invalid trace: " + "; ".join(errors))
    return {
        "schema": TRACE_SCHEMA,
        "scenario_id": trace["scenario_id"],
        "seed": trace["seed"],
        "engine": trace["engine"],
        "steps": [_validate_step(step, index) for index, step in enumerate(trace["steps"])],
    }


def write_canonical_trace(trace: Mapping[str, Any], path: Path) -> None:
    normalized = normalize_trace(trace)
    path.write_text(
        json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
