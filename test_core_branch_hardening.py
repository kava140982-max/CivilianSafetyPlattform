from __future__ import annotations

import json
from copy import deepcopy
from unittest.mock import patch

import numpy as np
import pytest

import formal_verifier
from formal_verifier import verify_time_layers
from production_pipeline import (
    DecisionState, DynamicsBounds, SafetyDecision, _fail_closed, _safe_review,
    demo_inputs, run_pipeline, validate_dynamics, validate_model_bounds,
)
from realtime_reachability import batch_reachability, broad_phase_grid, broad_phase_pairs
from safety_engine_prototype import (
    Ellipsoid2D, ScenarioValidationError, ScoutScenarioGenerator, convex_hull,
    demo_scenario, evaluate_safety, minkowski_support, outer_polygon_minkowski,
    point_in_convex_polygon, polygon_intersects_circle, propagate_ellipsoid,
    unit_directions, validate_scenario,
)
from sweep_and_broadphase import (
    _halfplane_intersection, blockwise_candidates, minkowski_disk_outer_polygon,
    sweep_margin, swept_polygon,
)


def test_pipeline_helpers_and_exact_timeout_boundary():
    review = _safe_review("reason", key=3)
    failed_closed = _fail_closed("bad", key=4)
    assert review.reasons == ["reason", "key=3"]
    assert failed_closed.reasons == ["bad", "key=4"]
    for decision, expected_state in (
        (review, DecisionState.REVIEW),
        (failed_closed, DecisionState.FAIL_CLOSED),
    ):
        assert decision.state is expected_state
        assert decision.human_review_required is True
        assert decision.actuator_command is None
        assert decision.checked_pairs == 0
        assert decision.solver_unknown_pairs == 0
        assert decision.model_invalid_objects == []
        assert decision.proof_records == []
        serialized = json.loads(decision.to_json())
        assert serialized["checked_pairs"] == 0
        assert serialized["solver_unknown_pairs"] == 0
        assert serialized["model_invalid_objects"] == []
        assert serialized["proof_records"] == []
    p, v, cov, previous, bounds = demo_inputs(1)
    assert p.shape == v.shape == previous.shape == (1, 2)
    assert cov.shape == (1, 2, 2)
    assert bounds.max_speed_mps.tolist() == [25.0]
    assert bounds.max_acceleration_mps2.tolist() == [5.0]
    validate_model_bounds(bounds, 1)
    with pytest.raises(ValueError):
        validate_model_bounds(bounds, 0)
    result = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1, z3_timeout_ms=1)
    assert result.state is DecisionState.PASS


def test_pipeline_rejects_coercion_and_reachability_and_solver_failures_closed():
    p, v, cov, previous, bounds = demo_inputs(2)
    malformed = run_pipeline(object(), v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert malformed.state is DecisionState.FAIL_CLOSED
    assert malformed.reasons[0] == "INPUT_NORMALIZATION_ERROR"
    assert malformed.reasons[1] == "error=TypeError"

    with patch("production_pipeline.batch_reachability", side_effect=MemoryError("synthetic")):
        failed = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert failed.state is DecisionState.FAIL_CLOSED
    assert failed.reasons[0] == "REACHABILITY_COMPUTATION_ERROR"

    p[1] = p[0] + [1.0, 0.0]
    with patch("production_pipeline.prove_disjoint", side_effect=RuntimeError("synthetic")):
        review = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert review.state is DecisionState.REVIEW
    assert review.proof_records[0]["error"] == "RuntimeError"
    assert review.solver_unknown_pairs == review.checked_pairs
    assert review.actuator_command is None


@pytest.mark.parametrize("field", ["positions", "velocities", "covariances"])
def test_pipeline_numeric_arrays_are_normalized_at_the_input_boundary(field):
    p, v, cov, previous, bounds = demo_inputs(2)
    if field == "positions":
        p = np.array([["not-a-number", "0"], ["1", "2"]], dtype=object)
    elif field == "velocities":
        v = np.array([["not-a-number", "0"], ["0", "0"]], dtype=object)
    else:
        cov = cov.astype(object)
        cov[0, 0, 0] = "not-a-number"

    result = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert result.state is DecisionState.FAIL_CLOSED
    assert result.human_review_required is True
    assert result.actuator_command is None
    assert result.reasons == ["INPUT_NORMALIZATION_ERROR", "error=ValueError"]


def test_pipeline_scalar_positions_fail_during_input_normalization():
    _, v, cov, previous, bounds = demo_inputs(2)
    result = run_pipeline(np.array(1.0), v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert result.state is DecisionState.FAIL_CLOSED
    assert result.human_review_required is True
    assert result.actuator_command is None
    assert result.reasons == ["INPUT_NORMALIZATION_ERROR", "error=TypeError"]


def test_pipeline_validates_solver_results_and_cancels_on_first_collision():
    p, v, cov, previous, bounds = demo_inputs(3)
    p[1] = p[0] + [1.0, 0.0]
    p[2] = p[0] + [1.5, 0.0]
    with patch("production_pipeline.prove_disjoint", side_effect=["PROVED_DISJOINT", "COLLISION_POSSIBLE"]) as solver:
        result = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert result.state is DecisionState.COLLISION_POSSIBLE
    assert result.checked_pairs >= 2
    assert result.proof_records[-1]["status"] == "COLLISION_POSSIBLE"
    assert solver.call_count == 2


def test_dynamics_checks_none_previous_and_sorted_violations():
    p = np.zeros((2, 2))
    v = np.array([[3.0, 0.0], [4.0, 0.0]])
    bounds = DynamicsBounds(np.ones(2), np.ones(2))
    assert validate_dynamics(p, np.zeros_like(v), None, 1.0, bounds) == []
    assert validate_dynamics(p, v, np.zeros_like(v), 1.0, bounds) == [0, 1]
    with pytest.raises(ValueError):
        validate_dynamics(p, np.zeros_like(v), np.array([[np.nan, 0], [0, 0]]), 1.0, bounds)


def _valid_scenario():
    return {
        "scenario_id": "test",
        "object_state": {
            "position_xy_m": [0.0, 0.0],
            "velocity_xy_mps": [1.0, 0.0],
            "covariance_xy_m2": [[2.0, 0.0], [0.0, 1.0]],
            "horizon_s": 1.0,
        },
        "crowd_zones": [{"zone_id": "z", "center_xy_m": [1000.0, 1000.0], "radius_m": 1.0, "density": 0.2}],
        "policy": {"requested_actions": ["observe"]},
    }


@pytest.mark.parametrize("mutate", [
    lambda x: x.pop("policy"),
    lambda x: x.update(extra=True),
    lambda x: x.update(scenario_id=""),
    lambda x: x.update(object_state=[]),
    lambda x: x["object_state"].update(extra=1),
    lambda x: x["object_state"].update(position_xy_m=[float("nan"), 0]),
    lambda x: x["object_state"].update(covariance_xy_m2=[[1, 2], [2, 1]]),
    lambda x: x["object_state"].update(horizon_s=121),
    lambda x: x.update(policy={"requested_actions": ["intercept"]}),
    lambda x: x.update(crowd_zones=[]),
    lambda x: x["crowd_zones"][0].update(radius_m=0),
    lambda x: x["crowd_zones"][0].update(density=1.1),
])
def test_scenario_validation_rejects_each_trust_boundary(mutate):
    scenario = _valid_scenario()
    mutate(scenario)
    with pytest.raises((ScenarioValidationError, TypeError, KeyError)):
        validate_scenario(scenario)


def test_model_output_is_parsed_without_repair_and_prompt_is_explicit():
    adapter = ScoutScenarioGenerator("local-test-model")
    request = adapter.build_request("synthetic request")
    assert request["model"] == "local-test-model"
    assert request["response_format"]["json_schema"]["strict"] is True
    assert "Never propose physical" in adapter.system_prompt()
    assert adapter.accept_model_output(__import__("json").dumps(_valid_scenario()))["scenario_id"] == "test"
    with pytest.raises(ValueError):
        adapter.accept_model_output("not json")


def test_ellipsoid_and_support_geometry_boundaries():
    ellipsoid = Ellipsoid2D(np.array([1.0, 2.0]), np.eye(2), 2.0)
    assert ellipsoid.support(np.array([2.0, 0.0])) == pytest.approx(3.0)
    assert np.allclose(ellipsoid.mean_boundary_point(np.array([2.0, 0.0])), [3.0, 2.0])
    with pytest.raises(ValueError):
        Ellipsoid2D(np.array([0.0, 0.0]), np.zeros((2, 2)), 1.0)
    with pytest.raises(ValueError):
        Ellipsoid2D(np.array([0.0, 0.0]), np.eye(2), 0.0)
    with pytest.raises(ValueError):
        ellipsoid.support(np.zeros(2))
    with pytest.raises(ValueError):
        unit_directions(31)
    assert unit_directions(32).shape == (32, 2)
    assert minkowski_support(ellipsoid, 0.0, np.array([1.0, 0.0])) == pytest.approx(3.0)
    with pytest.raises(ValueError):
        minkowski_support(ellipsoid, -1.0, np.array([1.0, 0.0]))


def test_outer_polygons_propagation_and_degenerate_halfplanes():
    square = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    expanded = minkowski_disk_outer_polygon(square, 0.25, direction_count=32)
    assert expanded.shape[0] >= 4
    with pytest.raises(ValueError):
        minkowski_disk_outer_polygon(square[:2], 1.0)
    with pytest.raises(ValueError):
        minkowski_disk_outer_polygon(square, -1.0)
    with pytest.raises(ValueError):
        _halfplane_intersection(np.array([[1.0, 0.0], [-1.0, 0.0]]), np.array([1.0, 1.0]))
    with pytest.raises(ValueError):
        minkowski_disk_outer_polygon(square, 0.0, direction_count=2)
    predicted = propagate_ellipsoid(np.zeros(2), np.ones(2), np.eye(2), np.eye(2), 0.0, 2.0)
    assert np.array_equal(predicted.center, [0.0, 0.0])
    with pytest.raises(ValueError):
        propagate_ellipsoid(np.zeros(2), np.ones(2), np.eye(2), np.eye(2), -0.1, 2.0)
    hull = convex_hull(np.array([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0], [0.5, 0.5]]))
    assert hull.shape == (4, 2)
    assert convex_hull(np.array([[2.0, 3.0]])).tolist() == [[2.0, 3.0]]
    assert convex_hull(np.array([[0, 0], [1, 0], [2, 0]])).shape[0] == 2


def test_polygon_circle_inside_edge_degenerate_and_separated_cases():
    square = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    assert point_in_convex_polygon(np.array([0.5, 0.5]), square)
    assert not point_in_convex_polygon(np.array([2.0, 2.0]), square)
    assert polygon_intersects_circle(square, np.array([0.5, 0.5]), 0.0)
    assert polygon_intersects_circle(square, np.array([2.0, 0.5]), 1.0)
    assert not polygon_intersects_circle(square, np.array([3.0, 3.0]), 0.1)
    with pytest.raises(ValueError):
        polygon_intersects_circle(square, np.array([0.0, 0.0]), -1.0)


def test_safety_evaluation_has_noncritical_and_critical_paths():
    safe = evaluate_safety(_valid_scenario())
    assert safe["critical_gate_status"] == "pass"
    assert safe["recommended_action"] == "observe"
    scenario = _valid_scenario()
    scenario["crowd_zones"][0].update(center_xy_m=[0.0, 0.0], radius_m=100.0, density=0.8)
    critical = evaluate_safety(scenario)
    assert critical["critical_gate_status"] == "fail"
    assert critical["recommended_action"] == "recommend_evacuation"
    assert critical["human_approval_required"] is True
    assert critical["actuator_command"] is None


def test_sweep_and_blockwise_candidate_contracts():
    assert sweep_margin(0.0, 0.0, 2.0) == 0.0
    with pytest.raises(ValueError):
        sweep_margin(1.0, -1.0, 1.0)
    square = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    swept = swept_polygon(square, 1.0, 0.0, 1.0, direction_count=32)
    assert swept.shape[0] >= 4
    centers = np.array([[[0.0, 0.0]], [[1.5, 0.0]], [[10.0, 0.0]]])
    radii = np.ones((3, 1))
    expected = {(0, 0, 1)}
    for block in (1, 2, 256):
        assert {tuple(row) for row in blockwise_candidates(centers, radii, block)} == expected
    assert blockwise_candidates(np.empty((0, 1, 2)), np.empty((0, 1))).shape == (0, 3)
    with pytest.raises(ValueError):
        blockwise_candidates(centers, np.ones((2, 1)))


def test_batch_reachability_weather_and_scalar_effects_are_monotone():
    p = np.zeros((1, 2)); v = np.zeros((1, 2)); cov = np.array([np.eye(2)])
    t = np.array([0.0, 2.0]); a = np.array([0.0])
    c0, r0 = batch_reachability(p, v, cov, t, a)
    c1, r1 = batch_reachability(
        p, v, cov, t, a, wind_xy=np.array([1.0, 0.0]),
        wind_uncertainty_mps=1.0, visibility_m=500.0, interference=0.5,
        q=2.0, object_radius_m=1.0, model_margin_m=0.0,
    )
    assert np.allclose(c1[0, 1], [2.0, 0.0])
    assert np.all(r1 >= 0)
    assert r0.shape == r1.shape == (1, 2)
    for kwargs in (
        {"wind_xy": [0.0]}, {"visibility_m": 0.0}, {"interference": 1.1},
        {"q": 0.0}, {"wind_uncertainty_mps": -1.0},
    ):
        with pytest.raises(ValueError):
            batch_reachability(p, v, cov, t, a, **kwargs)


def test_batch_reachability_defaults_and_each_radius_term_have_numerical_oracles():
    p = np.zeros((1, 2)); v = np.zeros((1, 2)); cov = np.array([np.eye(2)])
    times = np.array([0.0, 2.0]); acceleration = np.array([2.0])
    _, default_radii = batch_reachability(p, v, cov, times, acceleration)
    base_uncertainty = 3.0 * np.sqrt(1.1)
    np.testing.assert_allclose(default_radii[0], [base_uncertainty + 12.0, base_uncertainty + 16.0], rtol=1e-12)
    _, wind_radii = batch_reachability(p, v, cov, times, acceleration, wind_uncertainty_mps=0.5)
    assert wind_radii[0, 1] > default_radii[0, 1]
    _, visibility_radii = batch_reachability(p, v, cov, times, acceleration, visibility_m=0.5)
    assert visibility_radii[0, 1] > default_radii[0, 1]
    _, interference_radii = batch_reachability(p, v, cov, times, acceleration, interference=0.25)
    assert interference_radii[0, 1] > default_radii[0, 1]
    _, lower_q = batch_reachability(p, v, cov, times, acceleration, q=2.0)
    assert lower_q[0, 1] < default_radii[0, 1]
    _, no_object_margin = batch_reachability(p, v, cov, times, acceleration, object_radius_m=0.0)
    assert no_object_margin[0, 1] == pytest.approx(default_radii[0, 1] - 2.0)
    _, no_model_margin = batch_reachability(p, v, cov, times, acceleration, model_margin_m=0.0)
    assert no_model_margin[0, 1] == pytest.approx(default_radii[0, 1] - 10.0)


def test_grid_boundary_and_empty_result():
    centers = np.array([[[0.0, 0.0]], [[2.0, 0.0]]])
    radii = np.ones((2, 1))
    assert {tuple(x) for x in broad_phase_grid(centers, radii, cell_size=1.0)} == {(0, 0, 1)}
    assert broad_phase_grid(centers, radii, cell_size=0.5).shape == (1, 3)
    assert broad_phase_grid(np.empty((0, 1, 2)), np.empty((0, 1))).shape == (0, 3)
    with pytest.raises(ValueError):
        broad_phase_grid(np.array([[['not-a-number', 0.0]]]), np.ones((1, 1)))
    with pytest.raises(ValueError):
        broad_phase_grid(centers, radii, cell_size=float("inf"))
    with pytest.raises(ValueError):
        broad_phase_pairs(np.array([[['not-a-number', 0.0]]]), np.ones((1, 1)))


def test_time_layer_verifier_alignment_unknown_collision_and_full_clearance():
    layer = {"polygon_xy_m": [], "time_s": 1.0}
    with pytest.raises(ValueError):
        verify_time_layers([layer], [])
    with patch("formal_verifier.prove_disjoint", side_effect=["UNKNOWN", "PROVED_DISJOINT"]):
        status, records = verify_time_layers([layer, layer], [layer, layer])
    assert status == "UNKNOWN" and len(records) == 2
    with patch("formal_verifier.prove_disjoint", side_effect=["UNKNOWN", "COLLISION_POSSIBLE"]):
        status, records = verify_time_layers([layer, layer], [layer, layer])
    assert status == "COLLISION_POSSIBLE"
    assert records[-1]["status"] == "COLLISION_POSSIBLE"
    with patch("formal_verifier.prove_disjoint", return_value="PROVED_DISJOINT"):
        status, _ = verify_time_layers([layer], [layer])
    assert status == "PROVED_DISJOINT"
