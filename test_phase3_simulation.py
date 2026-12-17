#!/usr/bin/env python3
from __future__ import annotations

import unittest
import numpy as np

from phase3_simulation import (
    DigitalTwin,
    FaultType,
    ReplayHIL,
    TwinConfig,
    benchmark_callable,
    independent_safety_review,
    monte_carlo_reachability,
)


class DigitalTwinTests(unittest.TestCase):
    def setUp(self) -> None:
        self.positions = np.array([[0.0, 0.0], [100.0, 0.0]])
        self.velocities = np.array([[2.0, 0.0], [-1.0, 1.0]])

    def test_replay_is_deterministic_for_same_seed(self):
        twin = DigitalTwin(TwinConfig(dt_s=0.1, horizon_s=1.0, seed=7))
        first = twin.replay(self.positions, self.velocities)
        second = twin.replay(self.positions, self.velocities)
        for a, b in zip(first, second):
            np.testing.assert_array_equal(a.observed_positions_xy_m, b.observed_positions_xy_m)
            self.assertEqual(a.fault, b.fault)

    def test_fault_injection_degrades_quality_and_confidence(self):
        twin = DigitalTwin(TwinConfig(dt_s=0.1, horizon_s=1.0, seed=7))
        frames = twin.replay(self.positions, self.velocities, fault=FaultType.GNSS_JUMP, fault_time_s=0.5)
        before = [f for f in frames if f.time_s < 0.5][-1]
        after = [f for f in frames if f.time_s >= 0.5][0]
        self.assertGreater(before.sensor_quality, after.sensor_quality)
        self.assertGreater(before.track_confidence, after.track_confidence)
        self.assertEqual(after.fault, FaultType.GNSS_JUMP)
        self.assertIsNone(after.actuator_command)

    def test_c2_loss_is_not_silent(self):
        twin = DigitalTwin(TwinConfig(dt_s=0.1, horizon_s=0.5, seed=1))
        frames = twin.replay(self.positions, self.velocities, fault=FaultType.C2_LOSS, fault_time_s=0.0)
        self.assertTrue(all(frame.sensor_quality == 0.0 for frame in frames))
        self.assertTrue(all(frame.sensor_disagreement == 1.0 for frame in frames))


class MonteCarloTests(unittest.TestCase):
    def test_monte_carlo_is_seeded_and_finite(self):
        positions = np.array([[0.0, 0.0], [100.0, 0.0]])
        velocities = np.zeros((2, 2))
        cov = np.tile(np.eye(2), (2, 1, 1))
        times = np.array([0.0, 0.5, 1.0])
        acceleration = np.array([2.0, 2.0])
        first = monte_carlo_reachability(positions, velocities, cov, times, acceleration, samples=20, seed=3)
        second = monte_carlo_reachability(positions, velocities, cov, times, acceleration, samples=20, seed=3)
        np.testing.assert_array_equal(first["radius_max_m"], second["radius_max_m"])
        self.assertTrue(first["all_finite"])
        self.assertTrue(np.all(first["radius_max_m"] >= first["radius_min_m"]))


class HILAndReviewTests(unittest.TestCase):
    def test_replay_hil_is_fifo_and_rejects_commands(self):
        twin = DigitalTwin(TwinConfig(horizon_s=0.1))
        frame = twin.replay(np.array([[0.0, 0.0]]), np.array([[0.0, 0.0]]))[0]
        hil = ReplayHIL()
        hil.inject(frame)
        self.assertEqual(hil.read().time_s, frame.time_s)
        with self.assertRaises(RuntimeError):
            hil.read()

    def test_independent_review_finds_unsafe_record(self):
        review = independent_safety_review([
            {"state": "PASS", "human_review_required": False, "actuator_command": None},
            {"state": "PASS", "human_review_required": True, "actuator_command": None},
        ])
        self.assertEqual(review["status"], "FAIL")
        self.assertIn("PASS_WITH_HUMAN_REVIEW_FLAG", review["findings"])

    def test_latency_benchmark_has_percentiles(self):
        result = benchmark_callable(lambda: sum(range(10)), repetitions=5)
        self.assertEqual(result["repetitions"], 5.0)
        self.assertLessEqual(result["p95_ms"], result["max_ms"])
        self.assertLessEqual(result["p99_ms"], result["max_ms"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
