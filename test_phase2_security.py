#!/usr/bin/env python3
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from phase2_security import (
    IncidentRecord,
    PrivacyViolation,
    SecurityConfigurationError,
    build_sbom,
    load_secure_config,
    minimise_event,
    redact_for_llm,
    sha256_file,
    verify_digest,
)


ROOT = Path(__file__).parent


class ConfigurationTests(unittest.TestCase):
    def test_existing_config_has_explicit_civilian_flags(self):
        config = load_secure_config(ROOT / "config.json")
        self.assertTrue(config["safety_policy"]["no_physical_interception"])

    def test_secret_like_configuration_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text(json.dumps({"safety_policy": {
                "no_physical_interception": True,
                "no_target_control": True,
                "no_weaponization": True,
                "crowd_protection_priority": True,
            }, "api_key": "should-not-exist", "agents": 1, "simulation_duration_s": 1}))
            with self.assertRaises(SecurityConfigurationError):
                load_secure_config(path)


class PrivacyTests(unittest.TestCase):
    def test_event_is_minimised_to_allowlist(self):
        event = {
            "event_id": "e-1", "timestamp_s": 1.0, "zone_id": "family_north",
            "risk_state": "REVIEW", "confidence_band": "LOW",
            "sensor_quality_band": "MEDIUM", "human_review_required": True,
            "retention_class": "incident-review", "debug_value": "discarded",
        }
        result = minimise_event(event)
        self.assertNotIn("debug_value", result)
        self.assertEqual(result["privacy_mode"], "MINIMISED_NO_PERSONAL_DATA")

    def test_personal_and_raw_media_fields_are_rejected(self):
        with self.assertRaises(PrivacyViolation):
            minimise_event({"event_id": "e", "timestamp_s": 1, "raw_image": "bytes"})
        with self.assertRaises(PrivacyViolation):
            redact_for_llm({"scenario": {"person_id": "p-1"}})


class SBOMTests(unittest.TestCase):
    def test_sbom_is_deterministic_and_contains_declared_dependencies(self):
        first = build_sbom(ROOT)
        second = build_sbom(ROOT)
        self.assertEqual(first, second)
        names = {item["name"] for item in first["components"]}
        self.assertIn("numpy", names)
        self.assertIn("z3-solver", names)
        source_names = {item["name"] for item in first["source_artifacts"]}
        self.assertIn("phase2_security.py", source_names)
        self.assertIn("platform.jl", source_names)
        self.assertIn("test/runtests.jl", source_names)
        self.assertIn("config.json", source_names)
        self.assertGreater(len(first["source_artifacts"]), 0)

    def test_file_digest_verifies_and_detects_wrong_digest(self):
        path = ROOT / "phase2_security.py"
        digest = sha256_file(path)
        self.assertTrue(verify_digest(path, digest))
        self.assertFalse(verify_digest(path, "0" * 64))


class IncidentTests(unittest.TestCase):
    def test_incident_schema(self):
        record = IncidentRecord("INC-1", "HIGH", "integrity", "2026-12-16T23:00:00Z", True)
        record.validate()
        with self.assertRaises(ValueError):
            IncidentRecord("", "HIGH", "integrity", "now", True).validate()


if __name__ == "__main__":
    unittest.main(verbosity=2)
