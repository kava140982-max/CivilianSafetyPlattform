from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.trace_contract import (
    TRACE_SCHEMA,
    load_contract,
    normalize_trace,
    validate_trace,
)


ROOT = Path(__file__).parent


def valid_trace() -> dict:
    return {
        "schema": TRACE_SCHEMA,
        "scenario_id": "normal",
        "seed": 1,
        "engine": "python",
        "steps": [
            {
                "step": 0,
                "time_s": 0.0,
                "status": "RUNNING",
                "active_agents": [1, 2, 3],
                "failed_agents": [],
                "safety_blocks": 0,
                "emergency_brakes": 0,
                "candidate_count": 12,
                "solver_status": "NOT_APPLICABLE",
                "risk_values": {
                    "civilian_risk": 0.1250004,
                    "coordination_risk": 0.2,
                    "aggregate_risk": 0.2,
                },
                "communication_counters": {
                    "sent": 3,
                    "delivered": 2,
                    "dropped": 1,
                    "pending": 0,
                },
            },
        ],
    }


def test_contract_is_versioned_and_declares_required_d1_fields() -> None:
    contract = load_contract(ROOT / "trace_contract.json")
    assert contract["schema"] == TRACE_SCHEMA
    assert contract["status"] == "specification_only"
    assert contract["trace"]["step_required"] == [
        "step", "time_s", "status", "active_agents", "failed_agents",
        "safety_blocks", "emergency_brakes", "candidate_count", "solver_status",
        "risk_values", "communication_counters",
    ]


def test_valid_trace_normalizes_numbers_and_is_deterministic(tmp_path: Path) -> None:
    normalized = normalize_trace(valid_trace())
    assert normalized["steps"][0]["risk_values"]["civilian_risk"] == 0.125
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    from scripts.trace_contract import write_canonical_trace
    write_canonical_trace(valid_trace(), first)
    write_canonical_trace(valid_trace(), second)
    assert first.read_bytes() == second.read_bytes()
    assert json.loads(first.read_text(encoding="utf-8")) == normalized


@pytest.mark.parametrize(
    "change",
    [
        lambda trace: trace["steps"][0].update({"risk_values": {"civilian_risk": float("nan"), "coordination_risk": 0, "aggregate_risk": 0}}),
        lambda trace: trace["steps"][0].update({"active_agents": [2, 1]}),
        lambda trace: trace["steps"][0]["communication_counters"].update({"delivered": 4}),
        lambda trace: trace["steps"][0].update({"status": "UNKNOWN"}),
    ],
)
def test_invalid_trace_fails_closed(change) -> None:
    trace = valid_trace()
    change(trace)
    errors = validate_trace(trace)
    assert errors
    with pytest.raises(ValueError):
        normalize_trace(trace)
