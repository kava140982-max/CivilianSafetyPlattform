from __future__ import annotations

import json
from unittest.mock import patch

import numpy as np
import pytest

from production_pipeline import (
    DecisionState, DynamicsBounds, _fail_closed, _safe_review,
    demo_inputs, run_pipeline, validate_dynamics, validate_model_bounds,
)
from realtime_reachability import batch_reachability, broad_phase_grid, broad_phase_pairs


def test_fail_closed_and_review_contracts_are_distinct_and_non_actuating():
    failed = _fail_closed("x")
    review = _safe_review("x")
    assert failed.state is DecisionState.FAIL_CLOSED
    assert review.state is DecisionState.REVIEW
    for result in (failed, review):
        assert result.human_review_required is True
        assert result.actuator_command is None
        assert result.checked_pairs == result.solver_unknown_pairs == 0
        assert result.model_invalid_objects == []
        assert result.proof_records == []


@pytest.mark.parametrize("n", [0, -1, 1.5, True, None])
def test_model_bounds_reject_invalid_object_counts(n):
    bounds = DynamicsBounds(np.array([1.0]), np.array([1.0]))
    with pytest.raises((TypeError, ValueError)):
        validate_model_bounds(bounds, n)


@pytest.mark.parametrize("bad", [
    np.array([np.nan]), np.array([np.inf]), np.array([-np.inf]), np.array([-1.0]),
    np.array([1.0, 2.0]), np.array([[1.0]]),
])
def test_model_bounds_reject_nonfinite_negative_or_misshaped_limits(bad):
    with pytest.raises((TypeError, ValueError)):
        validate_model_bounds(DynamicsBounds(bad, np.array([1.0])), 1)
    with pytest.raises((TypeError, ValueError)):
        validate_model_bounds(DynamicsBounds(np.array([1.0]), bad), 1)


def test_model_bounds_validate_optional_jerk_without_mutating_inputs():
    speed = np.array([3.0, 4.0])
    accel = np.array([1.0, 2.0])
    jerk = np.array([0.0, 5.0])
    before = (speed.copy(), accel.copy(), jerk.copy())
    validate_model_bounds(DynamicsBounds(speed, accel, jerk), 2)
    for actual, expected in zip((speed, accel, jerk), before):
        np.testing.assert_array_equal(actual, expected)
    for bad in (np.array([-0.1, 1.0]), np.array([1.0]), np.array([1.0, np.nan])):
        with pytest.raises(ValueError):
            validate_model_bounds(DynamicsBounds(speed, accel, bad), 2)


def test_dynamics_speed_acceleration_thresholds_and_sorted_ids():
    p = np.zeros((3, 2))
    bounds = DynamicsBounds(np.array([1.0, 2.0, 3.0]), np.array([1.0, 2.0, 3.0]))
    v = np.array([[1.0, 0.0], [2.0001, 0.0], [0.0, 3.1]])
    prev = np.array([[0.0, 0.0], [0.0, 0.0], [0.0, 0.0]])
    assert validate_dynamics(p, v, prev, 1.0, bounds) == [1, 2]
    assert validate_dynamics(p, np.zeros_like(v), None, 1.0, bounds) == []


@pytest.mark.parametrize("dt", [0.0, -1.0, np.nan, np.inf, -np.inf])
def test_dynamics_reject_invalid_time_step(dt):
    with pytest.raises(ValueError):
        validate_dynamics(np.zeros((1, 2)), np.zeros((1, 2)), None, dt,
                          DynamicsBounds(np.ones(1), np.ones(1)))


@pytest.mark.parametrize("previous", [
    np.zeros((2, 2)), np.array([[np.nan, 0.0]]),
    np.array([[np.inf, 0.0]]), np.array([[0.0, 0.0, 0.0]]),
])
def test_dynamics_reject_invalid_previous_velocity_shapes_and_values(previous):
    with pytest.raises(ValueError):
        validate_dynamics(np.zeros((1, 2)), np.zeros((1, 2)), previous, 1.0,
                          DynamicsBounds(np.ones(1), np.ones(1)))


def test_dynamics_tolerance_is_applied_to_speed_and_acceleration_boundaries():
    p = np.zeros((1, 2))
    bounds = DynamicsBounds(np.array([1.0]), np.array([1.0]))
    assert validate_dynamics(p, np.array([[1.0 + 5e-10, 0.0]]),
                             np.array([[1.0 + 5e-10, 0.0]]), 1.0, bounds) == []
    assert validate_dynamics(p, np.array([[1.0 + 2e-9, 0.0]]),
                             np.array([[1.0 + 2e-9, 0.0]]), 1.0, bounds) == [0]


def test_batch_reachability_exact_center_and_radius_formula():
    p = np.array([[2.0, -1.0]])
    v = np.array([[3.0, 4.0]])
    cov = np.array([[[4.0, 0.0], [0.0, 1.0]]])
    times = np.array([0.0, 2.0])
    accel = np.array([2.0])
    centers, radii = batch_reachability(
        p, v, cov, times, accel, wind_xy=np.array([1.0, -1.0]),
        wind_uncertainty_mps=0.5, visibility_m=1000.0, interference=0.25,
        q=2.0, object_radius_m=1.0, model_margin_m=3.0,
    )
    np.testing.assert_allclose(centers[0], [[2.0, -1.0], [10.0, 5.0]])
    factor = 1.0 + min(4.0, 1000.0 / 1000.0)
    expected_uncertainty = 2.0 * np.sqrt(4.0 * factor * 1.5 + np.array([0.0, 2.0]) ** 2 * 0.25)
    expected = expected_uncertainty + 0.5 * 2.0 * times**2 + 1.0 + 3.0
    np.testing.assert_allclose(radii[0], expected)


@pytest.mark.parametrize("cov", [
    np.zeros((1, 2, 2)), np.array([[[1.0, 2.0], [2.0, 1.0]]]),
    np.array([[[1.0, np.nan], [np.nan, 1.0]]]),
])
def test_batch_reachability_rejects_non_positive_definite_or_nonfinite_covariance(cov):
    with pytest.raises(ValueError):
        batch_reachability(np.zeros((1, 2)), np.zeros((1, 2)), cov,
                           np.array([0.0]), np.ones(1))


@pytest.mark.parametrize("times", [
    np.array([]), np.array([[0.0]]), np.array([np.nan]), np.array([np.inf]),
    np.array([-1.0]), np.array([0.0, 0.0]), np.array([1.0, 0.0]),
])
def test_batch_reachability_rejects_invalid_time_domains(times):
    with pytest.raises(ValueError):
        batch_reachability(np.zeros((1, 2)), np.zeros((1, 2)),
                           np.array([np.eye(2)]), times, np.ones(1))


def test_broad_phase_pairs_match_independent_bruteforce_for_seeded_clouds():
    rng = np.random.default_rng(20261217)
    centers = rng.normal(size=(9, 4, 2)) * 20.0
    radii = rng.uniform(0.0, 8.0, size=(9, 4))
    actual = {tuple(map(int, row)) for row in broad_phase_pairs(centers, radii)}
    expected = set()
    for ti in range(centers.shape[1]):
        for i in range(centers.shape[0]):
            for j in range(i + 1, centers.shape[0]):
                delta = centers[i, ti] - centers[j, ti]
                if float(delta @ delta) <= float(radii[i, ti] + radii[j, ti]) ** 2:
                    expected.add((ti, i, j))
    assert actual == expected


def test_broad_phase_grid_is_a_superset_of_exact_pairs_for_seeded_clouds():
    rng = np.random.default_rng(42)
    centers = rng.normal(size=(12, 3, 2)) * 10.0
    radii = rng.uniform(0.0, 5.0, size=(12, 3))
    exact = {tuple(map(int, row)) for row in broad_phase_pairs(centers, radii)}
    for cell in (0.25, 1.0, 3.0, 10.0, 50.0):
        grid = {tuple(map(int, row)) for row in broad_phase_grid(centers, radii, cell_size=cell)}
        assert exact <= grid


@pytest.mark.parametrize("seed", [0, 1, 7, 42, 20261218])
@pytest.mark.parametrize("cell_size", [0.25, 1.0, 10.0, 50.0])
def test_broad_phase_grid_matches_exact_pairs_across_seeds_and_cell_boundaries(seed, cell_size):
    rng = np.random.default_rng(seed)
    centers = rng.uniform(-50.0, 50.0, size=(17, 4, 2))
    radii = rng.uniform(0.0, 4.0, size=(17, 4))
    exact = {tuple(map(int, row)) for row in broad_phase_pairs(centers, radii)}
    grid = {tuple(map(int, row)) for row in broad_phase_grid(
        centers, radii, cell_size=cell_size,
    )}
    assert grid == exact


def test_broad_phase_rejects_empty_or_malformed_pair_arrays():
    with pytest.raises(ValueError):
        broad_phase_pairs(np.empty((0, 1, 2)), np.empty((0, 1)))
    with pytest.raises(ValueError):
        broad_phase_pairs(np.zeros((1, 2)), np.ones((1, 1)))
    with pytest.raises(ValueError):
        broad_phase_grid(np.zeros((1, 1, 2)), np.array([[-1.0]]))


def test_pipeline_never_returns_pass_for_solver_unknown_or_exception():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + np.array([1.0, 0.0])
    for result_value in ("UNKNOWN", "UNRECOGNIZED"):
        with patch("production_pipeline.prove_disjoint", return_value=result_value):
            decision = run_pipeline(p, v, cov, previous, np.array([0.0, 0.5]), bounds, 0.1)
        assert decision.state is DecisionState.REVIEW
        assert decision.human_review_required and decision.actuator_command is None
    with patch("production_pipeline.prove_disjoint", side_effect=RuntimeError("solver")):
        decision = run_pipeline(p, v, cov, previous, np.array([0.0, 0.5]), bounds, 0.1)
    assert decision.state is DecisionState.REVIEW
    assert decision.solver_unknown_pairs == decision.checked_pairs

@pytest.mark.parametrize("tolerance", [-1.0, np.nan, np.inf, -np.inf, True])
def test_dynamics_rejects_invalid_tolerance(tolerance):
    with pytest.raises(ValueError):
        validate_dynamics(np.zeros((1, 2)), np.zeros((1, 2)), None, 1.0,
                          DynamicsBounds(np.ones(1), np.ones(1)), tolerance=tolerance)


def test_dynamics_accepts_numpy_integer_object_count():
    validate_model_bounds(DynamicsBounds(np.ones(2), np.ones(2)), np.int64(2))


@pytest.mark.parametrize("bad_n", [0, -1, 1.5, True, None])
def test_model_bounds_invalid_count_has_stable_diagnostic(bad_n):
    bounds = DynamicsBounds(np.array([1.0]), np.array([1.0]))
    with pytest.raises(ValueError, match="^n must be a positive integer object count$"):
        validate_model_bounds(bounds, bad_n)


@pytest.mark.parametrize("field", ["speed", "acceleration"])
def test_model_bounds_preserve_zero_limit_and_accept_numeric_string_coercion(field):
    zero = np.array([0.0], dtype=float)
    numeric_text = np.array(["1.25"])
    if field == "speed":
        bounds = DynamicsBounds(zero, numeric_text)
    else:
        bounds = DynamicsBounds(numeric_text, zero)
    validate_model_bounds(bounds, 1)


@pytest.mark.parametrize(
    ("bounds", "expected_message"),
    [
        (DynamicsBounds(np.array([-1.0]), np.array([1.0])), "invalid max_speed_mps"),
        (DynamicsBounds(np.array([1.0]), np.array([-1.0])), "invalid max_acceleration_mps2"),
        (DynamicsBounds(np.array([1.0]), np.array([1.0]), np.array([-1.0])), "invalid max_jerk_mps3"),
    ],
)
def test_model_bounds_report_exact_invalid_field(bounds, expected_message):
    with pytest.raises(ValueError, match=f"^{expected_message}$"):
        validate_model_bounds(bounds, 1)


def test_model_bounds_accept_numeric_string_jerk_and_zero_limits():
    bounds = DynamicsBounds(
        np.array([0.0]),
        np.array([0.0]),
        np.array(["0.0"]),
    )
    validate_model_bounds(bounds, 1)


def test_dynamics_rejects_nonfinite_positions_and_velocities_independently():
    bounds = DynamicsBounds(np.array([2.0]), np.array([2.0]))
    with pytest.raises(ValueError, match="^non-finite state or invalid dt$"):
        validate_dynamics(np.array([[np.nan, 0.0]]), np.zeros((1, 2)), None, 1.0, bounds)
    with pytest.raises(ValueError, match="^non-finite state or invalid dt$"):
        validate_dynamics(np.zeros((1, 2)), np.array([[0.0, np.inf]]), None, 1.0, bounds)


def test_dynamics_rejects_shape_mismatch_even_when_both_arrays_share_wrong_shape():
    bounds = DynamicsBounds(np.array([2.0]), np.array([2.0]))
    with pytest.raises(ValueError, match="^positions/velocities must be \\(N,2\\)$"):
        validate_dynamics(np.zeros((1, 1)), np.zeros((1, 1)), None, 1.0, bounds)


def test_dynamics_numeric_string_inputs_are_normalized_to_float():
    bounds = DynamicsBounds(np.array([2.0]), np.array([2.0]))
    invalid = validate_dynamics(
        np.array([["0.0", "0.0"]]),
        np.array([["1.0", "0.0"]]),
        np.array([["0.0", "0.0"]]),
        1.0,
        bounds,
    )
    assert invalid == []


def test_dynamics_threshold_equality_is_not_a_violation():
    bounds = DynamicsBounds(np.array([1.0]), np.array([1.0]))
    # The documented comparison is strictly greater-than; equality at the
    # configured tolerance boundary remains within the accepted envelope.
    assert validate_dynamics(
        np.zeros((1, 2)), np.array([[1.25, 0.0]]),
        np.zeros((1, 2)), 1.0, bounds, tolerance=0.25,
    ) == []


def test_dynamics_accepts_zero_tolerance_and_numeric_string_arrays():
    p = np.array([["0.0", "0.0"]])
    v = np.array([["0.0", "0.0"]])
    previous = np.array([["0.0", "0.0"]])
    bounds = DynamicsBounds(np.ones(1), np.ones(1))
    assert validate_dynamics(p, v, previous, 1.0, bounds, tolerance=0.0) == []


def test_dynamics_invalid_tolerance_has_stable_diagnostic():
    with pytest.raises(ValueError, match="^tolerance must be finite and non-negative$"):
        validate_dynamics(
            np.zeros((1, 2)), np.zeros((1, 2)), None, 1.0,
            DynamicsBounds(np.ones(1), np.ones(1)), tolerance=-1.0,
        )


@pytest.mark.parametrize("positions,velocities", [
    (np.array([0.0, 0.0]), np.zeros((1, 2))),
    (np.zeros((1, 3)), np.zeros((1, 3))),
    (np.zeros((1, 2)), np.zeros((2, 2))),
])
def test_dynamics_rejects_malformed_state_shapes_with_stable_diagnostic(positions, velocities):
    with pytest.raises(ValueError, match=r"^positions/velocities must be \(N,2\)$"):
        validate_dynamics(
            positions, velocities, None, 1.0,
            DynamicsBounds(np.ones(1), np.ones(1)),
        )


@pytest.mark.parametrize("positions,velocities", [
    (np.array([[np.nan, 0.0]]), np.zeros((1, 2))),
    (np.zeros((1, 2)), np.array([[np.inf, 0.0]])),
])
def test_dynamics_rejects_nonfinite_current_state_with_stable_diagnostic(positions, velocities):
    with pytest.raises(ValueError, match="^non-finite state or invalid dt$"):
        validate_dynamics(
            positions, velocities, None, 1.0,
            DynamicsBounds(np.ones(1), np.ones(1)),
        )


def test_dynamics_accepts_exact_speed_and_acceleration_thresholds():
    bounds = DynamicsBounds(np.array([1.0]), np.array([1.0]))
    assert validate_dynamics(
        np.zeros((1, 2)), np.array([[1.0, 0.0]]),
        np.array([[1.0, 0.0]]), 1.0, bounds, tolerance=0.0,
    ) == []
    assert validate_dynamics(
        np.zeros((1, 2)), np.array([[0.0, 0.0]]),
        np.array([[-1.0, 0.0]]), 1.0, bounds, tolerance=0.0,
    ) == []


def test_dynamics_previous_velocity_conversion_and_diagnostic():
    bounds = DynamicsBounds(np.ones(1), np.ones(1))
    assert validate_dynamics(
        np.zeros((1, 2)), np.zeros((1, 2)),
        np.array([["0.0", "0.0"]]), 1.0, bounds,
    ) == []
    with pytest.raises(ValueError, match="^invalid previous velocities$"):
        validate_dynamics(
            np.zeros((1, 2)), np.zeros((1, 2)),
            np.zeros((2, 2)), 1.0, bounds,
        )


def test_pipeline_sweeps_at_least_the_largest_forecast_layer_gap():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + np.array([1.0, 0.0])
    times = np.array([0.0, 0.5, 0.75])
    with patch("production_pipeline.swept_polygon", side_effect=lambda polygon, speed, accel, step: polygon) as sweep, \
         patch("production_pipeline.prove_disjoint", return_value="PROVED_DISJOINT"):
        decision = run_pipeline(p, v, cov, previous, times, bounds, dt_s=0.1)
    assert decision.state is DecisionState.PASS
    assert sweep.call_count >= 2
    assert all(call.args[3] == pytest.approx(0.5) for call in sweep.call_args_list)


def test_pipeline_model_invalid_decision_preserves_complete_diagnostic_contract():
    p, v, cov, previous, bounds = demo_inputs(2)
    v[0] = [bounds.max_speed_mps[0] + 1.0, 0.0]
    decision = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert decision.state is DecisionState.MODEL_INVALID
    assert decision.human_review_required is True
    assert decision.actuator_command is None
    assert decision.reasons == ["DYNAMIC_BOUND_VIOLATION", "reachability_model_not_trusted"]
    assert decision.checked_pairs == 0
    assert decision.solver_unknown_pairs == 0
    assert decision.model_invalid_objects == [0]
    assert decision.proof_records == []


def test_pipeline_timeout_and_validation_error_keep_stable_fail_closed_diagnostics():
    p, v, cov, previous, bounds = demo_inputs(2)
    timeout = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1, z3_timeout_ms=True)
    assert timeout.state is DecisionState.FAIL_CLOSED
    assert timeout.reasons == ["INVALID_SOLVER_TIMEOUT"]
    assert timeout.checked_pairs == timeout.solver_unknown_pairs == 0
    assert timeout.actuator_command is None

    invalid_previous = np.zeros((3, 2))
    invalid = run_pipeline(p, v, cov, invalid_previous, np.array([0.0]), bounds, 0.1)
    assert invalid.state is DecisionState.FAIL_CLOSED
    assert invalid.reasons == ["INPUT_OR_MODEL_VALIDATION_ERROR", "error=ValueError"]
    assert invalid.checked_pairs == invalid.solver_unknown_pairs == 0
    assert invalid.actuator_command is None


def test_pipeline_sweep_uses_two_layer_gap_and_preserves_single_layer_dt():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + np.array([1.0, 0.0])
    for times, expected_step in (
        (np.array([0.0, 0.5]), 0.5),
        (np.array([0.0]), 0.1),
        (np.array(["0.0", "0.5"]), 0.5),
    ):
        with patch("production_pipeline.swept_polygon", side_effect=lambda polygon, speed, accel, step: polygon) as sweep, \
             patch("production_pipeline.prove_disjoint", return_value="PROVED_DISJOINT"):
            decision = run_pipeline(p, v, cov, previous, times, bounds, dt_s=0.1)
        assert decision.state is DecisionState.PASS
        assert sweep.call_count >= 2
        assert all(call.args[3] == pytest.approx(expected_step) for call in sweep.call_args_list)


def test_pipeline_invalid_timeout_has_exact_fail_closed_reason():
    p, v, cov, previous, bounds = demo_inputs(1)
    decision = run_pipeline(p, v, cov, previous, np.array([0.0, 0.5]),
                            bounds, 0.1, z3_timeout_ms=0)
    assert decision.state is DecisionState.FAIL_CLOSED
    assert decision.reasons == ["INVALID_SOLVER_TIMEOUT"]
    assert decision.human_review_required is True
    assert decision.actuator_command is None


def test_pipeline_input_normalization_error_preserves_exact_diagnostic():
    p, v, cov, previous, bounds = demo_inputs(1)
    p = np.array([["not-a-number", "0.0"]])
    decision = run_pipeline(p, v, cov, previous, np.array([0.0, 0.5]), bounds, 0.1)
    assert decision.state is DecisionState.FAIL_CLOSED
    assert decision.reasons == ["INPUT_NORMALIZATION_ERROR", "error=ValueError"]
    assert decision.human_review_required is True
    assert decision.actuator_command is None


def test_pipeline_dynamics_validation_error_preserves_exact_diagnostic():
    p, v, cov, previous, bounds = demo_inputs(1)
    decision = run_pipeline(p, v, cov, previous, np.array([0.0, 0.5]), bounds, 0.0)
    assert decision.state is DecisionState.FAIL_CLOSED
    assert decision.reasons == ["INPUT_OR_MODEL_VALIDATION_ERROR", "error=ValueError"]
    assert decision.human_review_required is True
    assert decision.actuator_command is None


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("velocities", np.array([["not-a-number", "0.0"]])),
        ("covariances", np.full((1, 2, 2), "not-a-number")),
    ],
)
def test_pipeline_normalizes_velocity_and_covariance_arrays_at_input_boundary(field, bad_value):
    p, v, cov, previous, bounds = demo_inputs(1)
    if field == "velocities":
        v = bad_value
    else:
        cov = bad_value

    decision = run_pipeline(p, v, cov, previous, np.array([0.0, 0.5]), bounds, 0.1)

    assert decision.state is DecisionState.FAIL_CLOSED
    assert decision.reasons == ["INPUT_NORMALIZATION_ERROR", "error=ValueError"]
    assert decision.human_review_required is True
    assert decision.actuator_command is None


def test_pipeline_reachability_error_preserves_exact_diagnostic():
    from unittest.mock import patch

    p, v, cov, previous, bounds = demo_inputs(1)
    with patch("production_pipeline.batch_reachability", side_effect=ValueError("bad covariance")):
        decision = run_pipeline(p, v, cov, previous, np.array([0.0, 0.5]), bounds, 0.1)
    assert decision.state is DecisionState.FAIL_CLOSED
    assert decision.reasons == ["REACHABILITY_COMPUTATION_ERROR", "error=ValueError"]
    assert decision.human_review_required is True
    assert decision.actuator_command is None


def test_pipeline_proof_records_and_solver_call_preserve_both_swept_sets():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + np.array([1.0, 0.0])
    left, right = object(), object()
    with patch("production_pipeline.swept_polygon", side_effect=[left, right]), \
         patch("production_pipeline.prove_disjoint", return_value="PROVED_DISJOINT") as prove:
        decision = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert decision.state is DecisionState.PASS
    assert decision.human_review_required is False
    assert decision.reasons == ["ALL_CHECKED_CONSERVATIVE_SETS_DISJOINT"]
    assert decision.checked_pairs == 1
    assert decision.solver_unknown_pairs == 0
    assert decision.model_invalid_objects == []
    assert decision.proof_records == [{
        "time_index": 0, "object_a": 0, "object_b": 1, "status": "PROVED_DISJOINT",
    }]
    prove.assert_called_once_with(left, right, timeout_ms=100)


def test_pipeline_solver_exception_records_exact_unknown_and_requires_review():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + np.array([1.0, 0.0])
    with patch("production_pipeline.swept_polygon", return_value=np.zeros((4, 2))), \
         patch("production_pipeline.prove_disjoint", side_effect=RuntimeError("solver unavailable")):
        decision = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert decision.state is DecisionState.REVIEW
    assert decision.human_review_required is True
    assert decision.actuator_command is None
    assert decision.reasons == ["Z3_UNKNOWN_OR_TIMEOUT", "no_automatic_clearance"]
    assert decision.checked_pairs == 1
    assert decision.solver_unknown_pairs == 1
    assert decision.model_invalid_objects == []
    assert isinstance(decision.model_invalid_objects, list)
    assert decision.proof_records == [{
        "time_index": 0, "object_a": 0, "object_b": 1,
        "status": "UNKNOWN", "error": "RuntimeError",
    }]


def test_pipeline_collision_result_preserves_reason_counters_and_proof_record():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + np.array([1.0, 0.0])
    with patch("production_pipeline.swept_polygon", return_value=np.zeros((4, 2))), \
         patch("production_pipeline.prove_disjoint", return_value="COLLISION_POSSIBLE"):
        decision = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert decision.state is DecisionState.COLLISION_POSSIBLE
    assert decision.human_review_required is True
    assert decision.actuator_command is None
    assert decision.reasons == ["Z3_FOUND_INTERSECTION_OF_CONSERVATIVE_SWEPT_SETS"]
    assert decision.checked_pairs == 1
    assert decision.solver_unknown_pairs == 0
    assert decision.model_invalid_objects == []
    assert decision.proof_records == [{
        "time_index": 0, "object_a": 0, "object_b": 1, "status": "COLLISION_POSSIBLE",
    }]


def test_safety_decision_json_has_exact_schema_and_string_state():
    payload = json.loads(_safe_review("synthetic").to_json())
    assert set(payload) == {
        "state", "human_review_required", "actuator_command", "reasons",
        "checked_pairs", "solver_unknown_pairs", "model_invalid_objects",
        "proof_records",
    }
    assert payload["state"] == "REVIEW"
    assert payload["human_review_required"] is True
    assert payload["actuator_command"] is None


@pytest.mark.parametrize("bad_tolerance", ["1", None, True, object()])
def test_dynamics_rejects_nonnumeric_tolerance_with_exact_diagnostic(bad_tolerance):
    with pytest.raises(ValueError, match="^tolerance must be finite and non-negative$"):
        validate_dynamics(
            np.zeros((1, 2)), np.zeros((1, 2)), None, 1.0,
            DynamicsBounds(np.ones(1), np.ones(1)), tolerance=bad_tolerance,
        )


def test_demo_inputs_default_fixture_values_are_stable():
    positions, velocities, covariances, previous, bounds = demo_inputs()
    np.testing.assert_array_equal(
        positions,
        np.array([[-100.0, 100.0], [-40.0, 100.0], [20.0, 100.0], [80.0, 100.0]]),
    )
    assert velocities.shape == previous.shape == (4, 2)
    np.testing.assert_array_equal(velocities, np.zeros((4, 2)))
    np.testing.assert_array_equal(previous, np.zeros((4, 2)))
    np.testing.assert_array_equal(covariances, np.tile(np.eye(2), (4, 1, 1)))
    np.testing.assert_array_equal(bounds.max_speed_mps, np.full(4, 25.0))
    np.testing.assert_array_equal(bounds.max_acceleration_mps2, np.full(4, 5.0))


@pytest.mark.parametrize("broad_phase", [broad_phase_pairs, broad_phase_grid])
@pytest.mark.parametrize(
    ("centers", "radii"),
    [
        (np.array([[[np.nan, 0.0]]]), np.ones((1, 1))),
        (np.array([[[np.inf, 0.0]]]), np.ones((1, 1))),
        (np.zeros((1, 1, 2)), np.array([[np.nan]])),
        (np.zeros((1, 1, 2)), np.array([[np.inf]])),
        (np.zeros((1, 1, 2)), np.array([[-1.0]])),
        (np.zeros((1, 1, 3)), np.ones((1, 1))),
        (np.zeros((2, 1, 2)), np.ones((1, 1))),
    ],
)
def test_broad_phase_rejects_each_invalid_shape_or_radius_with_exact_diagnostic(
    broad_phase, centers, radii,
):
    with pytest.raises(
        ValueError,
        match="^centers/radii have invalid shape or non-finite/negative values$",
    ):
        broad_phase(centers, radii)


@pytest.mark.parametrize("broad_phase", [broad_phase_pairs, broad_phase_grid])
def test_broad_phase_accepts_zero_radius_tangent_point_contact(broad_phase):
    centers = np.array([[[0.0, 0.0]], [[0.0, 0.0]]])
    radii = np.zeros((2, 1))
    actual = broad_phase(centers, radii)
    assert {tuple(row) for row in actual} == {(0, 0, 1)}


def test_pair_broad_phase_normalizes_large_integer_radii_before_pair_arithmetic():
    centers = np.array([[[0.0, 0.0]], [[1.0e10, 0.0]]])
    radii = np.array([[2**62], [2**62]], dtype=np.int64)
    assert {tuple(row) for row in broad_phase_pairs(centers, radii)} == {(0, 0, 1)}


def test_grid_broad_phase_normalizes_large_integer_radii_before_cell_arithmetic():
    """The grid applies its float64 radius contract before bucketing."""
    centers = np.array([[[0.0, 0.0]], [[1.0e10, 0.0]]])
    radii = np.array([[2**62], [2**62]], dtype=np.int64)
    actual = {tuple(map(int, row)) for row in broad_phase_grid(
        centers, radii, cell_size=1.0e20,
    )}
    assert actual == {(0, 0, 1)}


@pytest.mark.parametrize("broad_phase", [broad_phase_pairs, broad_phase_grid])
@pytest.mark.parametrize("has_pair", [False, True])
def test_broad_phase_result_is_always_shaped_int64_triplets(broad_phase, has_pair):
    centers = np.array([[[0.0, 0.0]], [[0.0, 0.0]]])
    radii = np.ones((2, 1)) if has_pair else np.ones((1, 1))
    result = broad_phase(centers[:len(radii)], radii)
    assert result.shape == ((1, 3) if has_pair else (0, 3))
    assert result.dtype == np.dtype(np.int64)


@pytest.mark.parametrize("cell_size", [0.0, -1.0, np.nan, np.inf])
def test_grid_rejects_nonpositive_or_nonfinite_cell_size_with_exact_diagnostic(cell_size):
    centers = np.zeros((1, 1, 2))
    radii = np.ones((1, 1))
    with pytest.raises(ValueError, match="^cell_size must be finite and positive$"):
        broad_phase_grid(centers, radii, cell_size=cell_size)


@pytest.mark.parametrize(
    ("centers", "radii"),
    [
        (np.empty((0, 1, 2)), np.empty((0, 1))),
        (np.empty((1, 0, 2)), np.empty((1, 0))),
    ],
)
def test_grid_empty_input_returns_int64_triplets(centers, radii):
    result = broad_phase_grid(centers, radii)
    assert result.shape == (0, 3)
    assert result.dtype == np.dtype(np.int64)
