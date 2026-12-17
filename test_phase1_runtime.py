#!/usr/bin/env python3
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from phase1_runtime import (
    AuditChain,
    LLMScenarioGateway,
    RuntimeFrame,
    RuntimeMonitor,
    RuntimeState,
    combine_runtime_with_decision,
)
from safety_engine_prototype import demo_scenario


class RuntimeMonitorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.monitor = RuntimeMonitor(
            max_frame_age_s=1.0,
            min_sensor_quality=0.8,
            min_track_confidence=0.8,
            max_sensor_disagreement=0.2,
            expected_config_version="cfg-1",
            expected_safety_engine_version="safety-1",
            expected_geofence_digest="geo-abc",
        )

    def frame(self, **changes):
        values = dict(
            frame_id="f-1",
            timestamp_s=100.0,
            received_monotonic_s=10.0,
            sensor_quality=0.95,
            track_confidence=0.95,
            sensor_disagreement=0.05,
            config_version="cfg-1",
            safety_engine_version="safety-1",
            geofence_digest="geo-abc",
        )
        values.update(changes)
        return RuntimeFrame(**values)

    def test_healthy_frame(self):
        result = self.monitor.assess(self.frame(), now_monotonic_s=10.5)
        self.assertEqual(result.state, RuntimeState.HEALTHY)
        self.assertFalse(result.human_review_required)

    def test_stale_or_disagreeing_frame_requires_review(self):
        result = self.monitor.assess(self.frame(sensor_disagreement=0.4), now_monotonic_s=10.5)
        self.assertEqual(result.state, RuntimeState.REVIEW)
        self.assertTrue(result.human_review_required)

    def test_identity_mismatch_fails_closed(self):
        result = self.monitor.assess(self.frame(geofence_digest="tampered"), now_monotonic_s=10.5)
        self.assertEqual(result.state, RuntimeState.FAIL_CLOSED)

    def test_clock_regression_fails_closed(self):
        result = self.monitor.assess(self.frame(), now_monotonic_s=9.0)
        self.assertEqual(result.state, RuntimeState.FAIL_CLOSED)


class AuditReplayTests(unittest.TestCase):
    def test_hash_chain_round_trip_and_tamper_detection(self):
        chain = AuditChain()
        chain.append("runtime", {"state": "HEALTHY", "frame_id": "f-1"})
        chain.append("decision", {"state": "PASS", "actuator_command": None})
        self.assertTrue(chain.verify())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit.json"
            chain.dump(path)
            loaded = AuditChain.load_and_verify(path)
            self.assertEqual(loaded.records(), chain.records())
            tampered = json.loads(path.read_text())
            tampered[0]["payload"]["state"] = "FAIL_CLOSED"
            path.write_text(json.dumps(tampered))
            with self.assertRaises(ValueError):
                AuditChain.load_and_verify(path)


class LLMGatewayTests(unittest.TestCase):
    def test_valid_scenario_is_accepted_only_as_data(self):
        gateway = LLMScenarioGateway("llama-4-scout")
        result = gateway.accept(json.dumps(demo_scenario()))
        self.assertTrue(result.accepted)
        self.assertFalse(result.human_review_required)
        self.assertIsNone(result.scenario.get("actuator_command") if result.scenario else None)

    def test_malformed_and_forbidden_outputs_are_reviewed(self):
        gateway = LLMScenarioGateway("llama-4-scout")
        malformed = gateway.accept("not-json")
        self.assertFalse(malformed.accepted)
        self.assertTrue(malformed.human_review_required)
        forbidden = dict(demo_scenario())
        forbidden["actuator_command"] = {"type": "intercept"}
        rejected = gateway.accept(json.dumps(forbidden))
        self.assertFalse(rejected.accepted)
        self.assertEqual(rejected.reason, "FORBIDDEN_CONTROL_FIELD")

    def test_policy_injection_is_rejected(self):
        gateway = LLMScenarioGateway("llama-4-scout")
        scenario = demo_scenario()
        scenario["policy"]["requested_actions"] = ["override_policy"]
        result = gateway.accept(json.dumps(scenario))
        self.assertFalse(result.accepted)
        self.assertTrue(result.human_review_required)


class CombinationTests(unittest.TestCase):
    def test_runtime_health_cannot_upgrade_bad_decision(self):
        runtime = RuntimeMonitor(
            expected_config_version="cfg", expected_safety_engine_version="safety", expected_geofence_digest="geo"
        )
        frame = RuntimeFrame("f", 1.0, 1.0, 0.95, 0.95, 0.01, "cfg", "safety", "geo")
        assessment = runtime.assess(frame, now_monotonic_s=1.1)
        state, review, _ = combine_runtime_with_decision(assessment, "REVIEW")
        self.assertEqual(state, "REVIEW")
        self.assertTrue(review)

    def test_unhealthy_runtime_downgrades_pass(self):
        runtime = RuntimeMonitor(
            expected_config_version="cfg", expected_safety_engine_version="safety", expected_geofence_digest="geo"
        )
        frame = RuntimeFrame("f", 1.0, 1.0, 0.95, 0.95, 0.01, "cfg", "safety", "tampered")
        assessment = runtime.assess(frame, now_monotonic_s=1.1)
        state, review, reasons = combine_runtime_with_decision(assessment, "PASS")
        self.assertEqual(state, "FAIL_CLOSED")
        self.assertTrue(review)
        self.assertIn("GEOFENCE_INTEGRITY_MISMATCH", reasons)


if __name__ == "__main__":
    unittest.main(verbosity=2)
