#!/usr/bin/env python3
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).parent


class Phase4DocumentationTests(unittest.TestCase):
    def read(self, name: str) -> str:
        return (ROOT / name).read_text(encoding="utf-8")

    def test_operator_document_has_records_and_stop_rules(self):
        text = self.read("phase4_operator_duties.md")
        for required in ("Vor jedem Betrieb", "Während des Betriebs", "Nach dem Betrieb", "Stop- und Notfallpflichten"):
            self.assertIn(required, text)

    def test_training_document_has_role_specific_competence(self):
        text = self.read("phase4_training_program.md")
        for required in ("Fernpilot", "Safety Observer", "Wartung und Cybersecurity", "Prüfung und Wiederholung"):
            self.assertIn(required, text)

    def test_liability_document_has_evidence_and_insurance(self):
        text = self.read("phase4_liability_package.md")
        for required in ("Haftungsmatrix", "Versicherungsprüfung", "Beweispaket", "Änderungsmanagement"):
            self.assertIn(required, text)

    def test_geozone_document_has_no_go_and_u_space(self):
        text = self.read("phase4_geozone_site_authority_review.md")
        for required in ("Geozonenregister", "Standortdatenblatt", "U-space", "NO-GO", "Behördenpaket"):
            self.assertIn(required, text)

    def test_authority_package_is_not_falsely_authorized(self):
        status = json.loads((ROOT / "phase4_status.json").read_text(encoding="utf-8"))
        self.assertFalse(status["pilot_authorized"])
        self.assertEqual(status["site_review_status"], "NO_SITE_SPECIFIED")
        self.assertEqual(status["authority_submission_status"], "NOT_SUBMITTED")
        self.assertGreaterEqual(len(status["required_inputs_before_site_clearance"]), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
