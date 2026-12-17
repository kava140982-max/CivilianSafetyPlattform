#!/usr/bin/env python3
from __future__ import annotations

import unittest
from unittest.mock import patch
import numpy as np

from production_pipeline import (
    DecisionState,
    demo_inputs,
    run_pipeline,
)


class ProductionPipelineTests(unittest.TestCase):
    def test_safe_scene_passes(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        result = run_pipeline(p, v, c, prev, np.linspace(0.0, 0.5, 3), bounds, 0.1)
        self.assertEqual(result.state, DecisionState.PASS)
        self.assertFalse(result.human_review_required)
        self.assertIsNone(result.actuator_command)

    def test_speed_violation_becomes_model_invalid(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        v[1] = [100.0, 0.0]
        result = run_pipeline(p, v, c, prev, np.linspace(0.0, 0.5, 3), bounds, 0.1)
        self.assertEqual(result.state, DecisionState.MODEL_INVALID)
        self.assertEqual(result.model_invalid_objects, [1])
        self.assertTrue(result.human_review_required)

    def test_acceleration_violation_becomes_model_invalid(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        v[2] = [2.0, 0.0]
        result = run_pipeline(p, v, c, prev, np.linspace(0.0, 0.5, 3), bounds, 0.1)
        self.assertEqual(result.state, DecisionState.MODEL_INVALID)
        self.assertEqual(result.model_invalid_objects, [2])

    def test_unknown_is_never_converted_to_pass(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        # Force a candidate and make the formal verifier time out/return unknown.
        p[1] = [-95.0, 100.0]
        with patch("production_pipeline.prove_disjoint", return_value="UNKNOWN"):
            result = run_pipeline(p, v, c, prev, np.linspace(0.0, 0.5, 3), bounds, 0.1)
        self.assertEqual(result.state, DecisionState.REVIEW)
        self.assertTrue(result.human_review_required)
        self.assertGreater(result.solver_unknown_pairs, 0)

    def test_collision_possible_forces_review(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        p[1] = [-99.0, 100.0]
        with patch("production_pipeline.prove_disjoint", return_value="COLLISION_POSSIBLE"):
            result = run_pipeline(p, v, c, prev, np.linspace(0.0, 0.5, 3), bounds, 0.1)
        self.assertEqual(result.state, DecisionState.COLLISION_POSSIBLE)
        self.assertTrue(result.human_review_required)

    def test_bad_input_fails_closed(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        c[0, 0, 0] = float("nan")
        result = run_pipeline(p, v, c, prev, np.linspace(0.0, 0.5, 3), bounds, 0.1)
        self.assertEqual(result.state, DecisionState.FAIL_CLOSED)
        self.assertTrue(result.human_review_required)
        self.assertIsNone(result.actuator_command)

    def test_empty_time_vector_fails_closed(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        result = run_pipeline(p, v, c, prev, np.array([]), bounds, 0.1)
        self.assertEqual(result.state, DecisionState.FAIL_CLOSED)
        self.assertTrue(result.human_review_required)

    def test_non_finite_time_vector_fails_closed(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        for times in (np.array([0.0, np.nan]), np.array([0.0, np.inf])):
            with self.subTest(times=times):
                result = run_pipeline(p, v, c, prev, times, bounds, 0.1)
                self.assertEqual(result.state, DecisionState.FAIL_CLOSED)
                self.assertTrue(result.human_review_required)

    def test_multidimensional_time_vector_fails_closed(self) -> None:
        p, v, c, prev, bounds = demo_inputs()
        result = run_pipeline(p, v, c, prev, np.zeros((1, 2)), bounds, 0.1)
        self.assertEqual(result.state, DecisionState.FAIL_CLOSED)


if __name__ == "__main__":
    unittest.main(verbosity=2)
