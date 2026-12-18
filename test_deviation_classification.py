from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from scripts.deviation_classification import (
    DEVIATION_SCHEMA,
    compare_traces,
    minimize_scenario,
)
from scripts.python_trace import load_scenario, run_trace


ROOT = Path(__file__).parent


def traces() -> tuple[dict, dict]:
    trace = run_trace(load_scenario(ROOT / "examples" / "canonical_trace_scenario.json"))
    return trace, copy.deepcopy(trace)


def test_identical_traces_match_without_parity_claim() -> None:
    left, right = traces()
    result = compare_traces(left, right)
    assert result["schema"] == DEVIATION_SCHEMA
    assert result["status"] == "MATCH_WITHIN_TOLERANCE"
    assert result["deviation_count"] == 0
    assert result["parity_claim"] == "none"


def test_first_numeric_deviation_contains_step_values_delta_and_tolerance() -> None:
    left, right = traces()
    right["steps"][3]["risk_values"]["civilian_risk"] += 0.1
    result = compare_traces(left, right)
    first = result["first_deviation"]
    assert result["status"] == "DEVIATION_RECORDED"
    assert first["step"] == 3
    assert first["field"] == "risk_values.civilian_risk"
    assert first["classification"] == "numerisch"
    assert first["left"] != first["right"]
    assert "delta" in first and "tolerance" in first


def test_structural_deviations_are_classified() -> None:
    left, right = traces()
    right["steps"][2]["failed_agents"] = [2]
    right["steps"][2]["active_agents"] = [1, 3]
    result = compare_traces(left, right)
    assert any(item["classification"] == "failure_injection" for item in result["deviations"])

    left, right = traces()
    right["steps"][2]["communication_counters"]["pending"] += 1
    result = compare_traces(left, right)
    assert result["first_deviation"]["classification"] == "kommunikation"


def test_minimization_keeps_reproduction_and_removes_irrelevant_agents() -> None:
    scenario = load_scenario(ROOT / "examples" / "canonical_trace_scenario.json")

    def reproduces(candidate: dict) -> bool:
        return len(candidate["initial_state"]["agents"]) >= 2 and len(candidate["failure_events"]) >= 1

    minimized = minimize_scenario(scenario, reproduces)
    assert reproduces(minimized)
    assert len(minimized["initial_state"]["agents"]) == 2
    assert len(minimized["failure_events"]) == 1


def test_minimization_requires_reproduction() -> None:
    scenario = load_scenario(ROOT / "examples" / "canonical_trace_scenario.json")
    with pytest.raises(ValueError, match="does not reproduce"):
        minimize_scenario(scenario, lambda _candidate: False)
