from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.python_trace import load_scenario, run_trace, validate_scenario
from scripts.trace_contract import validate_trace
from safety_benchmark import CommsModel


ROOT = Path(__file__).parent
SCENARIO = ROOT / "examples" / "canonical_trace_scenario.json"


def test_canonical_scenario_validates_and_emits_contract_trace() -> None:
    scenario = load_scenario(SCENARIO)
    trace = run_trace(scenario)
    assert validate_scenario(scenario) == []
    assert validate_trace(trace) == []
    assert trace["engine"] == "python"
    assert trace["scenario_id"] == "canonical_normal"
    assert len(trace["steps"]) == 10
    assert trace["steps"][-1]["status"] in {"PASS", "REVIEW"}


def test_python_trace_is_deterministic() -> None:
    scenario = load_scenario(SCENARIO)
    assert run_trace(scenario) == run_trace(scenario)


def test_trace_communication_counters_remain_consistent() -> None:
    trace = run_trace(load_scenario(SCENARIO))
    for step in trace["steps"]:
        counters = step["communication_counters"]
        assert counters["delivered"] + counters["dropped"] <= counters["sent"]
        assert counters["pending"] >= 0
    assert trace["steps"][-1]["failed_agents"] == [3]


def test_trace_communication_draws_are_stable_for_python_julia_replay() -> None:
    model = CommsModel(0.2, 0.01, 0.2, 1, deterministic_trace=True)
    model.set_round(0)
    assert model._trace_uniform(1, 2, 0) == pytest.approx(0.29119026848507173, abs=1e-15)
    assert model._trace_uniform(1, 2, 1) == pytest.approx(0.24042076856692846, abs=1e-15)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda item: item["initial_state"]["agents"].reverse(),
        lambda item: item["communication"].update({"packet_loss": 1.0}),
        lambda item: item["time"].update({"dt_s": 0.0}),
        lambda item: item["failure_events"][0].update({"agent_id": 99}),
        lambda item: item["initial_state"]["object"]["position"].update({"x": float("inf")}),
    ],
)
def test_invalid_canonical_scenario_fails_closed(mutate) -> None:
    scenario = json.loads(SCENARIO.read_text(encoding="utf-8"))
    mutate(scenario)
    assert validate_scenario(scenario)
    with pytest.raises(ValueError):
        run_trace(scenario)
