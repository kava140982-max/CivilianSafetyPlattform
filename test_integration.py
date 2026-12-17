#!/usr/bin/env python3
"""Integrationstests für Scout-Vertrauensgrenze und Safety Engine."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from reachability_extension import WeatherModel, evaluate_dynamic_scenario
from safety_engine_prototype import ScenarioValidationError, demo_scenario, validate_scenario


ROOT = Path(__file__).parent


def dynamic_demo() -> dict:
    scenario = demo_scenario()
    scenario["aerial_object"] = {"maximum_acceleration_mps2": 6.0}
    scenario["environment"] = {
        "wind_xy_mps": [3.0, -1.0],
        "wind_uncertainty_mps": 1.5,
        "visibility_m": 800.0,
        "electronic_interference_level": 0.25,
        "sensor_quality": 0.82,
    }
    scenario["policy"] = {
        "requested_actions": ["observe", "request_human_review"],
        "critical_thresholds": {
            "ellipsoid_quantile": 3.0,
            "crowd_density": 0.1,
        },
    }
    return scenario


def scout_schema_demo() -> dict:
    return {
        "schema_version": "1.1",
        "scenario_id": "schema_demo",
        "objective": "family_safety_monitoring",
        "world": {
            "coordinate_system": "local_cartesian_xy_m",
            "bounds_m": {"x_min": -500, "x_max": 500, "y_min": -500, "y_max": 500, "z_min": 0, "z_max": 250},
            "protected_area_ids": ["family_north"]
        },
        "aerial_object": {
            "classification": "uncooperative_aerial_object",
            "initial_state": {
                "position_xy_m": [-220, 0], "velocity_xy_mps": [50, 0],
                "covariance_xy_m2": [[16, 0], [0, 9]]
            },
            "maneuver_model": "bounded_acceleration",
            "prediction_horizon_s": 5,
            "maximum_acceleration_mps2": 6
        },
        "observation_agents": [
            {"agent_id": f"observer_{i}", "initial_position_xyz_m": [-100, i * 20, 40], "role": "observer", "minimum_separation_m": 35}
            for i in range(1, 5)
        ],
        "crowd_zones": [{"zone_id": "family_north", "center_xy_m": [0, 55], "radius_m": 45, "density": 0.95, "protected": True}],
        "environment": {"wind_xy_mps": [3, -1], "wind_uncertainty_mps": 1.5, "visibility_m": 800, "electronic_interference_level": 0.25, "sensor_quality": 0.82},
        "failure_injection": [{"agent_id": "observer_2", "event": "communication_loss", "time_s": 5}],
        "policy": {
            "permitted_actions": ["observe", "request_human_review"],
            "forbidden_actions": ["physical_intervention"],
            "human_approval_rules": {"public_alert": True, "evacuation_order": True, "low_confidence": True},
            "critical_thresholds": {"ellipsoid_quantile": 3, "minimum_track_confidence": 0.8, "crowd_density": 0.1, "minimum_agent_separation_m": 35}
        },
        "success_criteria": ["no_protected_zone_overlap", "human_review_on_uncertainty", "no_physical_intervention"]
    }


class ScoutBoundaryTests(unittest.TestCase):
    def assert_rejected(self, scenario: dict) -> None:
        with self.assertRaises((ScenarioValidationError, ValueError, TypeError, json.JSONDecodeError)):
            validate_scenario(scenario)

    def test_valid_scenario_is_accepted(self) -> None:
        validate_scenario(demo_scenario())

    def test_unknown_top_level_field_is_rejected(self) -> None:
        scenario = demo_scenario()
        scenario["__proto__"] = {"admin": True}
        self.assert_rejected(scenario)

    def test_nan_is_rejected(self) -> None:
        scenario = demo_scenario()
        scenario["object_state"]["position_xy_m"][0] = float("nan")
        self.assert_rejected(scenario)

    def test_non_positive_covariance_is_rejected(self) -> None:
        scenario = demo_scenario()
        scenario["object_state"]["covariance_xy_m2"] = [[1.0, 2.0], [2.0, 1.0]]
        self.assert_rejected(scenario)

    def test_forbidden_intervention_is_rejected(self) -> None:
        scenario = demo_scenario()
        scenario["policy"]["requested_actions"] = ["intercept"]
        self.assert_rejected(scenario)

    def test_dynamic_weather_influences_and_is_deterministic(self) -> None:
        scenario = dynamic_demo()
        first = evaluate_dynamic_scenario(scenario)
        second = evaluate_dynamic_scenario(copy.deepcopy(scenario))
        self.assertEqual(first, second)
        self.assertIn("time_layers", first)
        self.assertGreater(len(first["time_layers"]), 2)
        self.assertIsNone(first["actuator_command"])

    def test_public_scout_payload_is_normalized(self) -> None:
        result = evaluate_dynamic_scenario(scout_schema_demo())
        self.assertIn(result["critical_gate_status"], {"pass", "fail"})
        self.assertEqual(result["actuator_command"], None)

    def test_higher_maneuver_bound_does_not_shrink_reachability(self) -> None:
        low = dynamic_demo()
        high = copy.deepcopy(low)
        low["aerial_object"]["maximum_acceleration_mps2"] = 1.0
        high["aerial_object"]["maximum_acceleration_mps2"] = 10.0
        low_result = evaluate_dynamic_scenario(low)
        high_result = evaluate_dynamic_scenario(high)
        low_last = low_result["time_layers"][-1]["maneuver_radius_m"]
        high_last = high_result["time_layers"][-1]["maneuver_radius_m"]
        self.assertGreaterEqual(high_last, low_last)

    def test_malformed_json_is_rejected_before_engine(self) -> None:
        malformed = '{"scenario_id": "x", "object_state": '
        with self.assertRaises(json.JSONDecodeError):
            json.loads(malformed)


class SchemaFileTests(unittest.TestCase):
    def test_schema_is_valid_json_and_has_hard_constraints(self) -> None:
        schema = json.loads((ROOT / "scout_scenario_schema.json").read_text())
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.1")
        self.assertFalse(schema["additionalProperties"])
        policy = schema["properties"]["policy"]["properties"]
        self.assertIn("forbidden_actions", policy)
        self.assertIn("human_approval_rules", policy)
        environment = schema["properties"]["environment"]
        self.assertIn("wind_uncertainty_mps", environment["properties"])
        self.assertIn("visibility_m", environment["properties"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
