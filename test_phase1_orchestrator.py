#!/usr/bin/env python3
from __future__ import annotations

import unittest
import numpy as np

from phase1_orchestrator import MonitoredSafetyPipeline
from phase1_runtime import RuntimeFrame, RuntimeMonitor
from production_pipeline import demo_inputs


class MonitoredPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.monitor = RuntimeMonitor(
            expected_config_version="cfg-1",
            expected_safety_engine_version="safety-1",
            expected_geofence_digest="geo-1",
        )
        self.pipeline = MonitoredSafetyPipeline(self.monitor)
        self.p, self.v, self.c, self.prev, self.bounds = demo_inputs()

    def frame(self, *, digest="geo-1", received=10.0):
        return RuntimeFrame(
            frame_id="frame-1",
            timestamp_s=100.0,
            received_monotonic_s=received,
            sensor_quality=0.95,
            track_confidence=0.95,
            sensor_disagreement=0.02,
            config_version="cfg-1",
            safety_engine_version="safety-1",
            geofence_digest=digest,
        )

    def execute(self, frame):
        return self.pipeline.run_frame(
            frame=frame,
            now_monotonic_s=10.1,
            positions=self.p,
            velocities=self.v,
            covariances=self.c,
            previous_velocities=self.prev,
            times=np.linspace(0.0, 0.5, 3),
            bounds=self.bounds,
            dt_s=0.1,
        )

    def test_healthy_frame_reaches_deterministic_engine(self):
        result = self.execute(self.frame())
        self.assertEqual(result["state"], "PASS")
        self.assertIsNone(result["actuator_command"])
        self.assertEqual(len(self.pipeline.audit.records()), 2)
        self.assertTrue(self.pipeline.audit.verify())

    def test_tampered_geofence_never_reaches_pass(self):
        result = self.execute(self.frame(digest="tampered"))
        self.assertEqual(result["state"], "FAIL_CLOSED")
        self.assertTrue(result["human_review_required"])
        self.assertIsNone(result["pipeline_decision"])
        self.assertTrue(self.pipeline.audit.verify())


if __name__ == "__main__":
    unittest.main(verbosity=2)
