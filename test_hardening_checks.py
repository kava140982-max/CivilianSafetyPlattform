from __future__ import annotations

import json
from pathlib import Path

import pytest

from production_pipeline import DecisionState, demo_inputs, run_pipeline
from scripts.hardening_checks import (
    collocated_inputs,
    evaluate_candidate_metrics,
    run_collocated_probe,
)


def test_decisions_expose_stable_machine_status_codes() -> None:
    positions, velocities, covariances, previous, bounds = demo_inputs(1)
    decision = run_pipeline(positions, velocities, covariances, previous, __import__("numpy").array([0.0]), bounds, 0.1)
    assert decision.state is DecisionState.PASS
    assert decision.status_code == "SAFETY_PASS"
    assert "status_code" not in json.loads(decision.to_json())


def test_collocated_probe_is_deterministic_and_records_worst_case() -> None:
    first = run_collocated_probe(objects=8, time_layers=2)
    second = run_collocated_probe(objects=8, time_layers=2)
    assert first == second
    assert first["probe"] == "collocated_agents"
    assert first["candidate_count"] == 56
    assert first["candidate_ratio"] == 1.0
    assert first["status"] == "FAIL"
    assert "CANDIDATE_RATIO_EXCEEDED" in first["reasons"]


def test_candidate_thresholds_distinguish_pass_warn_and_fail() -> None:
    assert evaluate_candidate_metrics(candidate_count=1, objects=10, time_layers=1, bucket_peak=2)["status"] == "PASS"
    assert evaluate_candidate_metrics(candidate_count=12, objects=10, time_layers=1, bucket_peak=2)["status"] == "WARN"
    result = evaluate_candidate_metrics(candidate_count=12, objects=10, time_layers=1, bucket_peak=11, max_bucket_size=10)
    assert result["status"] == "FAIL"
    assert result["reasons"] == ["CANDIDATE_RATIO_HIGH", "BUCKET_EXPLOSION"]


def test_hardening_inputs_fail_closed() -> None:
    with pytest.raises(ValueError):
        collocated_inputs(0)
    with pytest.raises(ValueError):
        collocated_inputs(2, 0)
    with pytest.raises(ValueError):
        evaluate_candidate_metrics(candidate_count=1, objects=2, time_layers=1, bucket_peak=1, warn_ratio=0.9, fail_ratio=0.1)
