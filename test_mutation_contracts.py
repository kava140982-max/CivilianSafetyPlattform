from __future__ import annotations

import json

import numpy as np
import pytest

from production_pipeline import (
    DecisionState,
    DynamicsBounds,
    _fail_closed,
    _safe_review,
    validate_model_bounds,
)


@pytest.mark.parametrize("bad_count", [True, False, np.bool_(True), 1.0, 1.5, None, "1", 0, -1])
def test_model_bounds_reject_non_integer_or_non_positive_object_counts(bad_count):
    with pytest.raises(ValueError, match="^n must be a positive integer object count$"):
        validate_model_bounds(
            DynamicsBounds(np.ones(1), np.ones(1)), bad_count
        )


def test_model_bounds_accept_python_and_numpy_positive_integers():
    bounds = DynamicsBounds(np.ones(2), np.ones(2))
    validate_model_bounds(bounds, 2)
    validate_model_bounds(bounds, np.int64(2))


def test_fail_closed_and_review_helpers_preserve_complete_safety_contract():
    for decision, expected_state, reason in (
        (_fail_closed("INPUT_INVALID", source="mutant-test"), DecisionState.FAIL_CLOSED, "INPUT_INVALID"),
        (_safe_review("SOLVER_UNKNOWN", source="mutant-test"), DecisionState.REVIEW, "SOLVER_UNKNOWN"),
    ):
        assert decision.state is expected_state
        assert decision.human_review_required is True
        assert decision.actuator_command is None
        assert decision.reasons == [reason, "source=mutant-test"]
        assert decision.checked_pairs == 0
        assert decision.solver_unknown_pairs == 0
        assert decision.model_invalid_objects == []
        assert decision.proof_records == []


def test_fail_closed_serialization_keeps_state_reason_and_no_actuator():
    decision = _fail_closed("REACHABILITY_COMPUTATION_ERROR", error="ValueError")
    payload = json.loads(decision.to_json())
    assert payload == {
        "state": "FAIL_CLOSED",
        "human_review_required": True,
        "actuator_command": None,
        "reasons": ["REACHABILITY_COMPUTATION_ERROR", "error=ValueError"],
        "checked_pairs": 0,
        "solver_unknown_pairs": 0,
        "model_invalid_objects": [],
        "proof_records": [],
    }
