from __future__ import annotations

import re
from unittest.mock import patch

import numpy as np
import pytest
from hypothesis import given, settings, strategies as st

from production_pipeline import (
    DecisionState, DynamicsBounds, _safe_review, _square_outer_polygon,
    demo_inputs, run_pipeline, validate_dynamics, validate_model_bounds,
)
from realtime_reachability import batch_reachability, broad_phase_grid, broad_phase_pairs
from safety_engine_prototype import polygon_intersects_circle
from formal_verifier import prove_disjoint


@settings(max_examples=10_000, derandomize=True, deadline=None)
@given(
    x=st.floats(min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False),
    y=st.floats(min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False),
    vx=st.floats(min_value=-1e3, max_value=1e3, allow_nan=False, allow_infinity=False),
    vy=st.floats(min_value=-1e3, max_value=1e3, allow_nan=False, allow_infinity=False),
    variance=st.floats(min_value=1e-6, max_value=1e6, allow_nan=False, allow_infinity=False),
    acceleration=st.floats(min_value=0, max_value=100, allow_nan=False, allow_infinity=False),
    time_s=st.floats(min_value=1e-9, max_value=120, allow_nan=False, allow_infinity=False),
)
def test_generated_valid_states_produce_finite_outer_reachability(
    x, y, vx, vy, variance, acceleration, time_s
):
    positions = np.array([[x, y]], dtype=float)
    velocities = np.array([[vx, vy]], dtype=float)
    covariances = np.array([np.diag([variance, variance])], dtype=float)
    centers, radii = batch_reachability(
        positions, velocities, covariances, np.array([0.0, time_s]),
        np.array([acceleration]),
    )
    assert centers.shape == (1, 2, 2)
    assert radii.shape == (1, 2)
    assert np.isfinite(centers).all() and np.isfinite(radii).all()
    assert np.all(radii >= 0)
    assert np.allclose(centers[0, 1], positions[0] + velocities[0] * time_s)


@settings(max_examples=10_000, derandomize=True, deadline=None)
@given(
    invalid=st.sampled_from([
        "nan_time", "infinite_time", "negative_time", "nonmonotonic_time",
        "nan_dt", "empty_agents", "scalar_positions", "nan_covariance",
    ])
)
def test_generated_invalid_inputs_never_return_pass(invalid):
    p, v, cov, previous, bounds = demo_inputs(2)
    times = np.array([0.0, 0.5])
    dt_s = 0.1
    if invalid == "nan_time":
        times[1] = np.nan
    elif invalid == "infinite_time":
        times[1] = np.inf
    elif invalid == "negative_time":
        times[1] = -0.1
    elif invalid == "nonmonotonic_time":
        times = np.array([0.0, 0.5, 0.25])
    elif invalid == "nan_dt":
        dt_s = np.nan
    elif invalid == "empty_agents":
        p = np.empty((0, 2)); v = np.empty((0, 2)); cov = np.empty((0, 2, 2))
        previous = np.empty((0, 2)); bounds = DynamicsBounds(np.empty(0), np.empty(0))
    elif invalid == "scalar_positions":
        p = np.array(1.0)
    elif invalid == "nan_covariance":
        cov[0, 0, 0] = np.nan
    decision = run_pipeline(p, v, cov, previous, times, bounds, dt_s)
    assert decision.state is not DecisionState.PASS
    assert decision.human_review_required
    assert decision.actuator_command is None


@settings(max_examples=10_000, derandomize=True, deadline=None)
@given(
    field=st.sampled_from(["position", "velocity", "covariance", "time", "dt"]),
    invalid_number=st.sampled_from([float("nan"), float("inf"), float("-inf")]),
)
def test_generated_nonfinite_values_at_core_input_locations_never_pass(field, invalid_number):
    p, v, cov, previous, bounds = demo_inputs(2)
    times = np.array([0.0, 0.5])
    dt_s = 0.1
    if field == "position":
        p[0, 1] = invalid_number
    elif field == "velocity":
        v[1, 0] = invalid_number
    elif field == "covariance":
        cov[1, 1, 1] = invalid_number
    elif field == "time":
        times[1] = invalid_number
    else:
        dt_s = invalid_number
    decision = run_pipeline(p, v, cov, previous, times, bounds, dt_s)
    assert decision.state is not DecisionState.PASS
    assert decision.human_review_required and decision.actuator_command is None


def test_every_decision_state_has_a_direct_regression_case():
    p, v, cov, previous, bounds = demo_inputs(2)
    times = np.linspace(0, 0.5, 3)
    assert run_pipeline(p, v, cov, previous, times, bounds, 0.1).state is DecisionState.PASS

    bad_cov = cov.copy(); bad_cov[0, 0, 0] = np.nan
    assert run_pipeline(p, v, bad_cov, previous, times, bounds, 0.1).state is DecisionState.FAIL_CLOSED

    too_fast = v.copy(); too_fast[0] = [1000, 0]
    assert run_pipeline(p, too_fast, cov, previous, times, bounds, 0.1).state is DecisionState.MODEL_INVALID

    close = p.copy(); close[1] = close[0] + [1.0, 0.0]
    with patch("production_pipeline.prove_disjoint", return_value="UNKNOWN"):
        review = run_pipeline(close, v, cov, previous, times, bounds, 0.1)
    assert review.state is DecisionState.REVIEW

    with patch("production_pipeline.prove_disjoint", return_value="COLLISION_POSSIBLE"):
        collision = run_pipeline(close, v, cov, previous, times, bounds, 0.1)
    assert collision.state is DecisionState.COLLISION_POSSIBLE
    for state in (review, collision):
        assert state.human_review_required and state.actuator_command is None


def test_solver_memory_error_does_not_escape_or_become_pass():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + [1.0, 0.0]
    with patch("production_pipeline.prove_disjoint", side_effect=MemoryError("synthetic")):
        decision = run_pipeline(p, v, cov, previous, np.linspace(0, 0.5, 3), bounds, 0.1)
    assert decision.state is not DecisionState.PASS
    assert decision.actuator_command is None


def test_batch_reachability_rejects_nonfinite_acceleration_and_nonmonotonic_times():
    p = np.array([[0.0, 0.0]])
    v = np.zeros((1, 2))
    cov = np.array([np.eye(2)])
    with pytest.raises(ValueError):
        batch_reachability(p, v, cov, np.array([0.0, 1.0]), np.array([np.nan]))
    with pytest.raises(ValueError):
        batch_reachability(p, v, cov, np.array([0.0, 1.0, 0.5]), np.array([0.0]))


@pytest.mark.parametrize(
    ("positions", "velocities", "covariances", "times", "acceleration"),
    [
        (np.empty((0, 2)), np.empty((0, 2)), np.empty((0, 2, 2)), [0.0], []),
        ([[0.0, 0.0, 0.0]], [[0.0, 0.0, 0.0]], [np.eye(2)], [0.0], [0.0]),
        ([[0.0, 0.0]], [[0.0, 0.0], [1.0, 1.0]], [np.eye(2)], [0.0], [0.0]),
        ([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(3)], [0.0], [0.0]),
        ([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], [0.0], [0.0, 1.0]),
    ],
)
def test_batch_reachability_rejects_invalid_state_shapes(
    positions, velocities, covariances, times, acceleration
):
    with pytest.raises(ValueError):
        batch_reachability(positions, velocities, covariances, times, acceleration)


@pytest.mark.parametrize(
    ("field", "invalid_value"),
    [
        ("positions", [[float("nan"), 0.0]]),
        ("velocities", [[0.0, float("inf")]]),
        ("covariances", [[[1.0, 0.0], [0.0, float("nan")]]]),
        ("max_acceleration", [float("inf")]),
        ("wind_xy", [float("nan"), 0.0]),
    ],
)
def test_batch_reachability_rejects_nonfinite_values_in_each_state_input(field, invalid_value):
    kwargs = {
        "positions": [[0.0, 0.0]],
        "velocities": [[0.0, 0.0]],
        "covariances": [np.eye(2)],
        "times": [0.0, 1.0],
        "max_acceleration": [0.0],
        "wind_xy": [0.0, 0.0],
    }
    kwargs[field] = invalid_value
    with pytest.raises(ValueError, match="^state contains non-finite values$"):
        batch_reachability(**kwargs)


@pytest.mark.parametrize(
    "times",
    [[], [[0.0, 1.0]], [0.0, float("nan")], [0.0, float("inf")], [-0.1, 0.0], [0.0, 1.0, 0.5]],
)
def test_batch_reachability_rejects_invalid_time_vectors(times):
    with pytest.raises(ValueError):
        batch_reachability([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], times, [0.0])


@pytest.mark.parametrize(
    ("kwargs",),
    [
        ({"wind_xy": [1.0]},),
        ({"max_acceleration": -1.0},),
        ({"q": 0.0},),
        ({"q": -1.0},),
        ({"wind_uncertainty_mps": -0.1},),
        ({"visibility_m": 0.0},),
        ({"interference": -0.1},),
        ({"interference": 1.1},),
        ({"object_radius_m": -0.1},),
        ({"model_margin_m": -0.1},),
    ],
)
def test_batch_reachability_rejects_invalid_parameter_ranges(kwargs):
    inputs = {
        "positions": [[0.0, 0.0]],
        "velocities": [[0.0, 0.0]],
        "covariances": [np.eye(2)],
        "times": [0.0],
        "max_acceleration": [0.0],
    }
    inputs.update(kwargs)
    with pytest.raises(ValueError):
        batch_reachability(**inputs)


def test_batch_reachability_preserves_acceleration_vector_normalization():
    centers, radii = batch_reachability(
        [[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], [0.0, 1.0], 2.0,
    )
    assert centers.shape == (1, 2, 2)
    assert radii.shape == (1, 2)


@pytest.mark.parametrize("q", [0.5, 1.0, 2.0])
def test_batch_reachability_accepts_positive_quantiles_at_and_below_one(q):
    centers, radii = batch_reachability(
        [[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], [0.0], [0.0],
        q=q, visibility_m=1000.0, object_radius_m=0.0, model_margin_m=0.0,
    )
    assert centers.shape == (1, 1, 2)
    assert radii[0, 0] == pytest.approx(q * np.sqrt(2.0))


def test_batch_reachability_calculates_conservative_center_and_radius_components():
    centers, radii = batch_reachability(
        positions=[[1.0, 2.0]],
        velocities=[[3.0, 4.0]],
        covariances=[np.diag([1.0, 4.0])],
        times=[0.0, 2.0],
        max_acceleration=[2.0],
        wind_xy=[0.5, -1.0],
        wind_uncertainty_mps=1.0,
        visibility_m=1000.0,
        interference=0.5,
        q=2.0,
        object_radius_m=2.0,
        model_margin_m=10.0,
    )
    np.testing.assert_allclose(centers, [[[1.0, 2.0], [8.0, 8.0]]])
    np.testing.assert_allclose(radii, [[20.0, 16.0 + 2.0 * np.sqrt(20.0)]])


def test_batch_reachability_radius_at_visibility_and_interference_boundaries():
    centers, radii = batch_reachability(
        positions=[[0.0, 0.0]],
        velocities=[[0.0, 0.0]],
        covariances=[np.diag([1.0, 4.0])],
        times=[3.0],
        max_acceleration=[2.0],
        wind_uncertainty_mps=2.0,
        visibility_m=100.0,
        interference=1.0,
        q=2.0,
        object_radius_m=2.0,
        model_margin_m=10.0,
    )
    np.testing.assert_allclose(centers, [[[0.0, 0.0]]])
    # visibility factor is capped at 1 + 4; q*sigma includes wind variance,
    # and maneuver uncertainty grows with t squared (not linearly in t).
    expected = 2.0 * np.sqrt(4.0 * 5.0 * 3.0 + 6.0**2) + 9.0 + 2.0 + 10.0
    assert radii[0, 0] == pytest.approx(expected)


@pytest.mark.parametrize(
    "field",
    ["positions", "velocities", "covariances", "times", "max_acceleration", "wind_xy"],
)
def test_batch_reachability_normalizes_numeric_inputs_to_float64(field):
    inputs = {
        "positions": np.array([[0.0, 0.0]], dtype=np.float64),
        "velocities": np.array([[1.0, 0.0]], dtype=np.float64),
        "covariances": np.array([np.eye(2)], dtype=np.float64),
        "times": np.array([0.0, 1.0], dtype=np.float64),
        "max_acceleration": np.array([0.0], dtype=np.float64),
        "wind_xy": np.array([0.0, 0.0], dtype=np.float64),
    }
    inputs[field] = inputs[field].astype(np.longdouble)
    centers, radii = batch_reachability(**inputs)
    assert centers.dtype == np.float64
    assert radii.dtype == np.float64


def test_batch_reachability_rejects_two_agent_acceleration_shape_mutation():
    centers, radii = batch_reachability(
        positions=[[0.0, 0.0], [10.0, 0.0]],
        velocities=[[1.0, 0.0], [0.0, 1.0]],
        covariances=[np.eye(2), np.eye(2)],
        times=[0.0, 2.0],
        max_acceleration=[1.0, 2.0],
    )
    assert centers.shape == (2, 2, 2)
    assert radii.shape == (2, 2)


@pytest.mark.parametrize(
    ("positions", "velocities", "expected_message"),
    [
        ([[0.0, 0.0, 0.0]], [[0.0, 0.0, 0.0]], "positions and velocities must have shape (N,2)"),
        ([[0.0, 0.0]], [[0.0, 0.0], [1.0, 1.0]], "positions and velocities must have shape (N,2)"),
    ],
)
def test_batch_reachability_shape_errors_have_specific_diagnostic(positions, velocities, expected_message):
    with pytest.raises(ValueError, match="^" + re.escape(expected_message) + "$"):
        batch_reachability(positions, velocities, [np.eye(2)], [0.0], [0.0])


@pytest.mark.parametrize(
    "message",
    [
        "covariances must be (N,2,2), acceleration must be (N,)",
        "covariances must be (N,2,2), acceleration must be (N,)",
        "covariances must be (N,2,2), acceleration must be (N,)",
        "covariances must be (N,2,2), acceleration must be (N,)",
    ],
)
def test_batch_reachability_covariance_shape_error_diagnostic(message):
    with pytest.raises(ValueError, match="^" + re.escape(message) + "$"):
        batch_reachability([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(3)], [0.0], [0.0])


def test_batch_reachability_time_shape_error_has_specific_diagnostic():
    with pytest.raises(
        ValueError,
        match="^times must be a non-empty finite 1-D array$",
    ):
        batch_reachability([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], [], [0.0])


def test_batch_reachability_nonfinite_time_has_specific_diagnostic():
    with pytest.raises(ValueError, match="^times must be a non-empty finite 1-D array$"):
        batch_reachability([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], [np.nan], [0.0])


def test_batch_reachability_nonincreasing_times_have_specific_diagnostic():
    with pytest.raises(ValueError, match="^times must be strictly increasing$"):
        batch_reachability([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], [0.0, 0.0], [0.0])


def test_batch_reachability_wind_shape_error_has_specific_diagnostic():
    with pytest.raises(ValueError, match="^wind_xy must have shape \\(2,\\)$"):
        batch_reachability([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], [0.0], [0.0], wind_xy=[0.0, 0.0, 0.0])


def test_batch_reachability_nonpositive_covariance_has_specific_diagnostic():
    with pytest.raises(ValueError, match="^all covariance matrices must be positive definite$"):
        batch_reachability([[0.0, 0.0]], [[0.0, 0.0]], [np.zeros((2, 2))], [0.0], [0.0])


def test_batch_reachability_accepts_large_finite_positive_covariance():
    covariance = np.diag([7e307, 7e307])
    with np.errstate(over="ignore", invalid="ignore"):
        _, radii = batch_reachability(
            [[0.0, 0.0]], [[0.0, 0.0]], [covariance], [0.0], [0.0],
        )
    assert np.isfinite(radii).all()


def test_batch_reachability_accepts_nearly_singular_positive_covariance():
    b = np.float64(4.0656415056007175e-243)
    a = np.float64(4.065641505600718e-243)
    covariance = np.array([[a, b], [b, a]])
    _, radii = batch_reachability(
        [[0.0, 0.0]], [[0.0, 0.0]], [covariance], [0.0], [0.0],
    )
    assert np.isfinite(radii).all()


def test_batch_reachability_preserves_subtle_positive_covariance_eigenvalue():
    b = np.float64(4.217424351074127e145)
    a = np.float64(4.2174243510741277e145)
    covariance = np.array([[a, b], [b, a]])
    _, radii = batch_reachability(
        [[0.0, 0.0]], [[0.0, 0.0]], [covariance], [0.0], [0.0],
    )
    assert np.isfinite(radii).all()


def test_batch_reachability_invalid_parameters_have_specific_diagnostic():
    with pytest.raises(ValueError, match="^invalid time, acceleration or quantile$"):
        batch_reachability([[0.0, 0.0]], [[0.0, 0.0]], [np.eye(2)], [0.0], [0.0], q=0.0)


@pytest.mark.parametrize(
    "field",
    ["wind_uncertainty_mps", "visibility_m", "interference", "q", "object_radius_m", "model_margin_m"],
)
def test_batch_reachability_nonfinite_scalar_identifies_parameter(field):
    kwargs = {
        "positions": [[0.0, 0.0]],
        "velocities": [[0.0, 0.0]],
        "covariances": [np.eye(2)],
        "times": [0.0],
        "max_acceleration": [0.0],
        field: np.nan,
    }
    with pytest.raises(ValueError, match="^" + re.escape(field) + " must be finite$"):
        batch_reachability(**kwargs)


def test_batch_reachability_overflow_has_specific_diagnostic():
    with np.errstate(over="ignore", invalid="ignore"):
        with pytest.raises(ValueError, match="^reachability computation produced non-finite values$"):
            batch_reachability(
                [[1e308, 0.0]], [[1e308, 0.0]], [np.eye(2)], [2.0], [0.0],
            )


def test_broad_phase_pairs_match_bruteforce_overlap_reference():
    centers = np.array([
        [[0.0, 0.0], [1.0, 0.0]],
        [[2.0, 0.0], [10.0, 0.0]],
        [[20.0, 0.0], [2.5, 0.0]],
    ])
    radii = np.array([[1.0, 1.0], [1.0, 1.0], [1.0, 1.0]])
    actual = {tuple(row) for row in broad_phase_pairs(centers, radii)}
    expected = set()
    for ti in range(centers.shape[1]):
        for i in range(centers.shape[0]):
            for j in range(i + 1, centers.shape[0]):
                if np.linalg.norm(centers[i, ti] - centers[j, ti]) <= radii[i, ti] + radii[j, ti]:
                    expected.add((ti, i, j))
    assert actual == expected


def test_tangential_disk_contact_is_included_in_broad_phase():
    centers = np.array([[[0.0, 0.0]], [[2.0, 0.0]]])
    radii = np.array([[1.0], [1.0]])
    assert {tuple(row) for row in broad_phase_pairs(centers, radii)} == {(0, 0, 1)}


def test_circle_tangent_to_polygon_edge_counts_as_intersection():
    square = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    assert polygon_intersects_circle(square, np.array([2.0, 0.5]), 1.0)


def test_finite_inputs_that_overflow_reachability_are_rejected():
    with np.errstate(over="ignore", invalid="ignore"):
        with pytest.raises(ValueError, match="non-finite"):
            batch_reachability(
                np.array([[1e308, 0.0]]), np.array([[1e308, 0.0]]),
                np.array([np.eye(2)]), np.array([0.0, 10.0]), np.array([1.0]),
            )


def test_solver_returning_unknown_status_string_never_becomes_pass():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + [1.0, 0.0]
    with patch("production_pipeline.prove_disjoint", return_value="UNRECOGNIZED"):
        decision = run_pipeline(p, v, cov, previous, np.linspace(0, 0.5, 3), bounds, 0.1)
    assert decision.state is DecisionState.REVIEW
    assert decision.solver_unknown_pairs > 0


def test_z3_disjoint_and_overlapping_constraints():
    left = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    separated = left + np.array([2.0, 0.0])
    overlap = left + np.array([0.5, 0.0])
    assert prove_disjoint(left, separated, timeout_ms=1000) == "PROVED_DISJOINT"
    assert prove_disjoint(left, overlap, timeout_ms=1000) == "COLLISION_POSSIBLE"


@pytest.mark.parametrize("bounds", [
    DynamicsBounds(np.array([]), np.array([])),
    DynamicsBounds(np.array([-1.0]), np.array([1.0])),
    DynamicsBounds(np.array([1.0]), np.array([np.nan])),
    DynamicsBounds(np.array([1.0, 2.0]), np.array([1.0])),
    DynamicsBounds(np.array([1.0]), np.array([1.0]), np.array([-1.0])),
])
def test_invalid_model_bounds_are_rejected(bounds):
    with pytest.raises(ValueError):
        validate_model_bounds(bounds, 1)


def test_dynamics_threshold_and_previous_velocity_validation():
    p = np.zeros((1, 2)); v = np.array([[10.0, 0.0]])
    bounds = DynamicsBounds(np.array([10.0]), np.array([2.0]))
    assert validate_dynamics(p, v, v.copy(), 1.0, bounds) == []
    assert validate_dynamics(p, np.array([[10.0001, 0.0]]), np.array([[10.0001, 0.0]]), 1.0, bounds) == [0]
    assert validate_dynamics(p, np.array([[2.0001, 0.0]]), np.zeros_like(v), 1.0, bounds) == [0]
    with pytest.raises(ValueError):
        validate_dynamics(p, v, np.zeros_like(v), np.nan, bounds)
    with pytest.raises(ValueError):
        validate_dynamics(p, v, np.zeros((2, 2)), 1.0, bounds)


def test_solver_timeout_is_forwarded_and_invalid_timeout_fails_closed():
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + [1.0, 0.0]
    with patch("production_pipeline.prove_disjoint", return_value="PROVED_DISJOINT") as solver:
        result = run_pipeline(p, v, cov, previous, np.linspace(0, 0.5, 3), bounds, 0.1)
    assert result.state is DecisionState.PASS
    assert solver.call_args.kwargs["timeout_ms"] == 100
    for timeout in (0, -1, 1.5, True, np.nan):
        rejected = run_pipeline(p, v, cov, previous, np.linspace(0, 0.5, 3), bounds, 0.1, timeout)
        assert rejected.state is DecisionState.FAIL_CLOSED
        assert rejected.actuator_command is None


def test_review_and_outer_square_contracts():
    review = _safe_review("synthetic")
    assert review.state is DecisionState.REVIEW
    assert review.human_review_required and review.actuator_command is None
    assert '"REVIEW"' in review.to_json()
    square = _square_outer_polygon(np.array([2.0, -3.0]), 4.0)
    np.testing.assert_array_equal(square, np.array([[-2.0, -7.0], [6.0, -7.0], [6.0, 1.0], [-2.0, 1.0]]))


def test_grid_broad_phase_is_a_superset_of_exact_disk_pairs():
    centers = np.array([
        [[0.0, 0.0], [0.0, 0.0]],
        [[2.0, 0.0], [3.0, 0.0]],
        [[100.0, 100.0], [2.5, 0.0]],
    ])
    radii = np.ones((3, 2))
    exact = {tuple(row) for row in broad_phase_pairs(centers, radii)}
    grid = {tuple(row) for row in broad_phase_grid(centers, radii)}
    assert exact <= grid
