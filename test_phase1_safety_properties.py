#!/usr/bin/env python3
"""Phase-1-Property-Tests für die zivile Fail-Closed-Safety-Baseline."""
from __future__ import annotations

import unittest
import numpy as np

from production_pipeline import DecisionState, DynamicsBounds, demo_inputs, run_pipeline
from realtime_reachability import batch_reachability, broad_phase_grid, broad_phase_pairs


class SafetyPropertyTests(unittest.TestCase):
    def _inputs(self):
        positions = np.array([[0.0, 0.0], [100.0, 0.0], [-100.0, 50.0]])
        velocities = np.array([[2.0, 0.0], [-1.0, 1.0], [0.0, -2.0]])
        cov = np.tile(np.diag([1.0, 2.0]), (3, 1, 1))
        times = np.array([0.0, 0.2, 0.5, 1.0])
        accel = np.array([2.0, 3.0, 1.0])
        return positions, velocities, cov, times, accel

    def test_higher_uncertainty_never_shrinks_reachability(self):
        p, v, cov, t, a = self._inputs()
        _, r_small = batch_reachability(p, v, cov, t, a, q=2.0)
        _, r_large = batch_reachability(p, v, cov, t, a, q=4.0)
        self.assertTrue(np.all(r_large >= r_small))

    def test_higher_acceleration_never_shrinks_reachability(self):
        p, v, cov, t, a = self._inputs()
        _, r_small = batch_reachability(p, v, cov, t, a, q=3.0)
        _, r_large = batch_reachability(p, v, cov, t, a * 2.0, q=3.0)
        self.assertTrue(np.all(r_large >= r_small))

    def test_reachability_is_deterministic(self):
        args = self._inputs()
        first = batch_reachability(*args)
        second = batch_reachability(*args)
        np.testing.assert_array_equal(first[0], second[0])
        np.testing.assert_array_equal(first[1], second[1])

    def test_grid_broad_phase_does_not_drop_exact_candidates(self):
        p, v, cov, t, a = self._inputs()
        centers, radii = batch_reachability(p, v, cov, t, a)
        exact = {tuple(row) for row in broad_phase_pairs(centers, radii)}
        grid = {tuple(row) for row in broad_phase_grid(centers, radii)}
        self.assertTrue(exact.issubset(grid))

    def test_non_finite_environment_input_is_rejected(self):
        p, v, cov, t, a = self._inputs()
        with self.assertRaises(ValueError):
            batch_reachability(p, v, cov, t, a, wind_xy=np.array([np.nan, 0.0]))

    def test_pipeline_never_exposes_actuator_command(self):
        p, v, c, prev, bounds = demo_inputs()
        result = run_pipeline(p, v, c, prev, np.linspace(0.0, 0.5, 3), bounds, 0.1)
        self.assertIsNone(result.actuator_command)
        self.assertIn(result.state, set(DecisionState))


if __name__ == "__main__":
    unittest.main(verbosity=2)
