#!/usr/bin/env python3
"""Fail-closed Universal Scenario Contract 1.0 and Civilian-Safety adapter."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
import re
from typing import Any, Mapping

SCHEMA = "universal-scenario/1.0"
VERSION = "1.0.0"
_ID = re.compile(r"^[a-z][a-z0-9]*(?:[-_.][a-z0-9]+)*$")
_SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
_STATUSES = {"PASS", "FAIL", "REVIEW", "UNKNOWN", "NOT_APPLICABLE"}
_CLASSES = {"network", "agent", "data", "time", "resource", "interface"}
_REQUIRED = {"schema", "scenario_id", "domain", "version", "seed", "agents", "environment", "timeline", "constraints", "fault_model", "invariants", "expected_outcomes"}

class ScenarioContractError(ValueError):
    def __init__(self, code: str, message: str, field: str | None = None):
        self.code, self.field = code, field
        super().__init__(message)

def _fail(code: str, message: str, field: str | None = None) -> ScenarioContractError:
    return ScenarioContractError(code, message, field)

def _finite(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise _fail("INVALID_NUMBER", f"{field} must be finite", field)
    return float(value)

def _id(value: Any, field: str) -> str:
    if not isinstance(value, str) or _ID.fullmatch(value) is None:
        raise _fail("INVALID_ID", f"{field} has invalid identifier format", field)
    return value

def _object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise _fail("INVALID_OBJECT", f"{field} must be an object", field)
    return deepcopy(dict(value))

def _list(value: Any, field: str, maximum: int) -> list[Any]:
    if not isinstance(value, list) or len(value) > maximum:
        raise _fail("INVALID_LIST", f"{field} must be a list with at most {maximum} items", field)
    return deepcopy(value)

def _exact_keys(value: Mapping[str, Any], required: set[str], field: str) -> None:
    keys = set(value)
    if keys != required:
        raise _fail("SCENARIO_KEYS_INVALID", f"{field} keys must be exactly {sorted(required)}", field)

def _validate_injections(injections: list[Any]) -> list[dict[str, Any]]:
    from failure_injection import normalize_injection
    result = [normalize_injection(item) for item in injections]
    ids = [item["injection_id"] for item in result]
    if len(ids) != len(set(ids)):
        raise _fail("DUPLICATE_INJECTION", "fault_model injections must have unique IDs", "fault_model.injections")
    return result

def normalize_scenario(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and canonicalize a universal scenario without executing it."""
    if not isinstance(raw, Mapping):
        raise _fail("SCENARIO_NOT_OBJECT", "scenario root must be an object")
    _exact_keys(raw, _REQUIRED, "scenario")
    if raw["schema"] != SCHEMA:
        raise _fail("UNSUPPORTED_SCENARIO_SCHEMA", f"schema must be {SCHEMA!r}", "schema")
    scenario_id, domain = _id(raw["scenario_id"], "scenario_id"), _id(raw["domain"], "domain")
    version = raw["version"]
    if not isinstance(version, str) or _SEMVER.fullmatch(version) is None:
        raise _fail("INVALID_VERSION", "version must be strict semver", "version")
    seed = raw["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise _fail("INVALID_SEED", "seed must be an integer", "seed")
    agents = _list(raw["agents"], "agents", 256)
    if not agents:
        raise _fail("EMPTY_AGENTS", "agents must not be empty", "agents")
    normalized_agents = []
    agent_ids = []
    for index, item in enumerate(agents):
        obj = _object(item, f"agents[{index}]")
        _exact_keys(obj, {"agent_id", "type", "initial_state"}, f"agents[{index}]")
        agent_id = _id(obj["agent_id"], f"agents[{index}].agent_id")
        if agent_id in agent_ids:
            raise _fail("DUPLICATE_AGENT", f"duplicate agent: {agent_id}", "agents")
        agent_ids.append(agent_id)
        if not isinstance(obj["type"], str) or not obj["type"]:
            raise _fail("INVALID_AGENT_TYPE", "agent type must be non-empty", f"agents[{index}].type")
        normalized_agents.append({"agent_id": agent_id, "type": obj["type"], "initial_state": obj["initial_state"]})
    normalized_agents.sort(key=lambda item: item["agent_id"])
    environment = _object(raw["environment"], "environment")
    if len(environment) > 128:
        raise _fail("OBJECT_TOO_LARGE", "environment has too many properties", "environment")
    timeline = _object(raw["timeline"], "timeline")
    _exact_keys(timeline, {"start_s", "step_s", "horizon_s"}, "timeline")
    start, step, horizon = (_finite(timeline[key], f"timeline.{key}") for key in ("start_s", "step_s", "horizon_s"))
    if start < 0 or step <= 0 or horizon <= start:
        raise _fail("INVALID_TIMELINE", "timeline must satisfy 0 <= start < horizon and step > 0", "timeline")
    constraints = _list(raw["constraints"], "constraints", 256)
    normalized_constraints = []
    for index, item in enumerate(constraints):
        obj = _object(item, f"constraints[{index}]")
        _exact_keys(obj, {"constraint_id", "kind", "parameters"}, f"constraints[{index}]")
        normalized_constraints.append({"constraint_id": _id(obj["constraint_id"], f"constraints[{index}].constraint_id"), "kind": str(obj["kind"]), "parameters": _object(obj["parameters"], f"constraints[{index}].parameters")})
    fault_model = _object(raw["fault_model"], "fault_model")
    _exact_keys(fault_model, {"injections"}, "fault_model")
    injections = _validate_injections(_list(fault_model["injections"], "fault_model.injections", 256))
    invariants = _list(raw["invariants"], "invariants", 256)
    normalized_invariants = []
    for index, item in enumerate(invariants):
        obj = _object(item, f"invariants[{index}]")
        _exact_keys(obj, {"rule_id", "description", "severity"}, f"invariants[{index}]")
        if obj["severity"] not in {"low", "medium", "high", "critical"} or not isinstance(obj["description"], str) or not obj["description"]:
            raise _fail("INVALID_INVARIANT", "invalid invariant", f"invariants[{index}]")
        normalized_invariants.append({"rule_id": _id(obj["rule_id"], f"invariants[{index}].rule_id"), "description": obj["description"], "severity": obj["severity"]})
    expected = _list(raw["expected_outcomes"], "expected_outcomes", 256)
    normalized_expected = []
    for index, item in enumerate(expected):
        obj = _object(item, f"expected_outcomes[{index}]")
        if set(obj) - {"outcome_id", "expected_status", "description"} or not {"outcome_id", "expected_status"}.issubset(obj):
            raise _fail("INVALID_EXPECTED_OUTCOME", "invalid expected outcome fields", f"expected_outcomes[{index}]")
        if obj["expected_status"] not in _STATUSES:
            raise _fail("INVALID_EXPECTED_STATUS", "unsupported expected status", f"expected_outcomes[{index}].expected_status")
        normalized_expected.append({"outcome_id": _id(obj["outcome_id"], f"expected_outcomes[{index}].outcome_id"), "expected_status": obj["expected_status"], **({"description": obj["description"]} if "description" in obj else {})})
    return {"schema": SCHEMA, "scenario_id": scenario_id, "domain": domain, "version": version, "seed": seed, "agents": normalized_agents, "environment": environment, "timeline": {"start_s": round(start, 9), "step_s": round(step, 9), "horizon_s": round(horizon, 9)}, "constraints": normalized_constraints, "fault_model": {"injections": injections}, "invariants": normalized_invariants, "expected_outcomes": normalized_expected}

def adapt_civilian_scenario(canonical: Mapping[str, Any]) -> dict[str, Any]:
    """Map the existing civilian canonical input into the universal contract."""
    if not isinstance(canonical, Mapping):
        raise _fail("SCENARIO_NOT_OBJECT", "civilian scenario must be an object")
    initial = canonical.get("initial_state", {})
    agents = [{"agent_id": f"agent-{item['agent_id']}", "type": "civilian-safety-agent", "initial_state": {"position": item["position"], "velocity": item["velocity"], "status": item["status"]}} for item in initial.get("agents", [])]
    failures = [{"schema": "failure-injection/1.0", "injection_id": f"agent-failure-{index}", "class": "agent", "parameters": {"agent_id": f"agent-{event['agent_id']}", "time_s": event["time_s"]}, "seed": canonical.get("seed", 0), "expected_effect": event["kind"], "status": "UNKNOWN"} for index, event in enumerate(canonical.get("failure_events", []))]
    rules = [{"rule_id": item["rule_id"], "description": item["description"], "severity": item["severity"]} for item in canonical.get("expected_safety_rules", [])]
    universal = {"schema": SCHEMA, "scenario_id": canonical.get("scenario_id", "civilian-safety-scenario"), "domain": "civilian-safety", "version": VERSION, "seed": canonical.get("seed", 0), "agents": agents, "environment": {"initial_state": initial, "communication": canonical.get("communication", {}), "parameters": canonical.get("parameters", {})}, "timeline": {"start_s": canonical.get("time", {}).get("start_s", 0.0), "step_s": canonical.get("time", {}).get("dt_s", 0.1), "horizon_s": canonical.get("time", {}).get("horizon_s", 1.0)}, "constraints": [], "fault_model": {"injections": failures}, "invariants": rules, "expected_outcomes": [{"outcome_id": "scenario-completion", "expected_status": "PASS", "description": "Scenario completes under declared constraints."}]}
    return normalize_scenario(universal)

def canonical_bytes(scenario: Mapping[str, Any]) -> bytes:
    return (json.dumps(normalize_scenario(scenario), ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()

def scenario_sha256(scenario: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(scenario)).hexdigest()
