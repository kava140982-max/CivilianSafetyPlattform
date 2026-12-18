from __future__ import annotations
from typing import Any


def injection(injection_id: str, kind: str, parameters: dict[str, Any], seed: int, effect: str) -> dict[str, Any]:
    classes = {"packet-loss": "network", "partition": "network", "agent-failure": "agent", "inconsistent-state": "data", "recovery": "resource", "timeout": "time"}
    return {"schema": "failure-injection/1.0", "injection_id": injection_id, "class": classes[kind], "parameters": {"kind": kind, **parameters}, "seed": seed, "expected_effect": effect, "status": "UNKNOWN"}


def expected(rule_id: str, description: str, severity: str = "high") -> dict[str, str]:
    return {"rule_id": rule_id, "description": description, "severity": severity}


def outcome(outcome_id: str, description: str) -> dict[str, str]:
    return {"outcome_id": outcome_id, "expected_status": "PASS", "description": description}
