from __future__ import annotations

import copy
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from phase1_runtime import AuditChain, LLMScenarioGateway, RuntimeFrame, RuntimeMonitor, RuntimeState
from phase2_security import PrivacyViolation, SecurityConfigurationError, load_secure_config, minimise_event, redact_for_llm
from production_pipeline import DecisionState, demo_inputs, run_pipeline
from scripts.release_checks import validate_report
from scripts.trace_contract import TRACE_SCHEMA, validate_trace
from safety_engine_prototype import demo_scenario, validate_scenario

ROOT = Path(__file__).resolve().parent


def _valid_config() -> dict:
    return {
        "safety_policy": {
            "no_physical_interception": True,
            "no_target_control": True,
            "no_weaponization": True,
            "crowd_protection_priority": True,
        },
        "agents": 1,
        "simulation_duration_s": 1,
    }


def _valid_trace() -> dict:
    return {
        "schema": TRACE_SCHEMA,
        "scenario_id": "synthetic-boundary",
        "seed": 7,
        "engine": "python",
        "steps": [{
            "step": 0,
            "time_s": 0.0,
            "status": "PASS",
            "active_agents": [1],
            "failed_agents": [],
            "safety_blocks": 0,
            "emergency_brakes": 0,
            "candidate_count": 0,
            "solver_status": "NOT_APPLICABLE",
            "risk_values": {"civilian_risk": 0.0, "coordination_risk": 0.0, "aggregate_risk": 0.0},
            "communication_counters": {"sent": 0, "delivered": 0, "dropped": 0, "pending": 0},
        }],
    }


@pytest.mark.parametrize("secret_key", ["password", "TOKEN", "nested_secret", "private_key"])
def test_config_rejects_secret_like_keys_at_every_depth(tmp_path: Path, secret_key: str) -> None:
    config = _valid_config()
    config["metadata"] = {secret_key: "synthetic-secret"}
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(SecurityConfigurationError):
        load_secure_config(path)


@pytest.mark.parametrize("mutation", [
    lambda c: c["safety_policy"].pop("no_target_control"),
    lambda c: c.update(agents=0),
    lambda c: c.update(simulation_duration_s=-1),
    lambda c: c.update(safety_policy=True),
])
def test_config_is_fail_closed_for_missing_or_invalid_safety_invariants(tmp_path: Path, mutation) -> None:
    config = _valid_config()
    mutation(config)
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises((SecurityConfigurationError, TypeError)):
        load_secure_config(path)


@pytest.mark.parametrize("field", ["person_id", "device_identifier", "face_embedding", "raw_video", "gps_track_person"])
def test_privacy_boundary_rejects_identifying_and_raw_media_fields(field: str) -> None:
    with pytest.raises(PrivacyViolation):
        minimise_event({"event_id": "e-1", "timestamp_s": 1, field: "synthetic"})
    with pytest.raises(PrivacyViolation):
        redact_for_llm({"scenario": {field: "synthetic"}})


def test_privacy_boundary_is_allowlist_and_does_not_forward_unknown_fields() -> None:
    result = minimise_event({"event_id": "e-1", "timestamp_s": 1, "debug": {"secret": "x"}, "zone_id": "z"})
    assert set(result) == {"event_id", "timestamp_s", "zone_id", "privacy_mode"}


@pytest.mark.parametrize("payload", [
    {"actuator_command": {"type": "intercept"}},
    {"flight_command": "land"},
    {"control_target": "person-1"},
    {"override_policy": True},
])
def test_llm_gateway_never_accepts_control_fields(payload: dict) -> None:
    gateway = LLMScenarioGateway("local-test-model")
    scenario = demo_scenario()
    scenario.update(payload)
    result = gateway.accept(json.dumps(scenario))
    assert not result.accepted
    assert result.human_review_required
    assert result.scenario is None


@pytest.mark.parametrize("model_output", ["not-json", "[]", "null", "{}"])
def test_llm_gateway_rejects_malformed_or_non_object_output(model_output: str) -> None:
    result = LLMScenarioGateway("local-test-model").accept(model_output)
    assert (result.accepted, result.human_review_required, result.scenario) == (False, True, None)


@pytest.mark.parametrize("action", ["intercept", "collide", "ram", "disable", "force_control", "execute_shell"])
def test_scenario_validator_rejects_unallowlisted_or_physical_actions(action: str) -> None:
    scenario = demo_scenario()
    scenario["policy"]["requested_actions"] = [action]
    with pytest.raises((ValueError, TypeError)):
        validate_scenario(scenario)


def test_audit_chain_export_isolation_preserves_integrity() -> None:
    chain = AuditChain()
    chain.append("decision", {"nested": {"state": "PASS"}})
    exported = chain.records()
    exported[0]["payload"]["nested"]["state"] = "FAIL_CLOSED"
    assert chain.verify()
    assert chain.records()[0]["payload"]["nested"]["state"] == "PASS"


@pytest.mark.parametrize("document", ["{}", "null", "[{}]"])
def test_audit_chain_rejects_malformed_persisted_documents(tmp_path: Path, document: str) -> None:
    path = tmp_path / "audit.json"
    path.write_text(document, encoding="utf-8")
    with pytest.raises((ValueError, TypeError, KeyError, IndexError)):
        AuditChain.load_and_verify(path)


def test_runtime_integrity_mismatch_and_nonfinite_data_fail_closed() -> None:
    monitor = RuntimeMonitor(expected_config_version="cfg", expected_safety_engine_version="eng", expected_geofence_digest="geo")
    frame = RuntimeFrame("f", 1.0, 1.0, 0.95, 0.95, 0.01, "tampered", "eng", "geo")
    result = monitor.assess(frame, now_monotonic_s=1.1)
    assert result.state is RuntimeState.FAIL_CLOSED
    assert "CONFIG_VERSION_MISMATCH" in result.reasons
    nan_frame = RuntimeFrame("f", float("nan"), 1.0, 0.95, 0.95, 0.01, "cfg", "eng", "geo")
    assert monitor.assess(nan_frame, now_monotonic_s=1.1).state is RuntimeState.FAIL_CLOSED


@pytest.mark.parametrize("timeout", [0, -1, True, 1.5, "100"])
def test_pipeline_never_proceeds_with_invalid_solver_timeout(timeout) -> None:
    p, v, cov, previous, bounds = demo_inputs(2)
    result = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1, z3_timeout_ms=timeout)
    assert result.state is DecisionState.FAIL_CLOSED
    assert result.human_review_required
    assert result.actuator_command is None


def test_pipeline_solver_unknown_cannot_become_pass() -> None:
    p, v, cov, previous, bounds = demo_inputs(2)
    p[1] = p[0] + [1.0, 0.0]
    with patch("production_pipeline.prove_disjoint", return_value="UNKNOWN"):
        result = run_pipeline(p, v, cov, previous, np.array([0.0]), bounds, 0.1)
    assert result.state is DecisionState.REVIEW
    assert result.human_review_required
    assert result.actuator_command is None


def test_report_parser_rejects_duplicate_keys_and_nonstandard_numbers(tmp_path: Path) -> None:
    duplicate = tmp_path / "duplicate.json"
    duplicate.write_text('{"schema_version":"2.0","schema_version":"tampered"}', encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate JSON key"):
        validate_report(duplicate, ROOT / "config.json")
    nonfinite = tmp_path / "nonfinite.json"
    nonfinite.write_text('{"schema_version":NaN}', encoding="utf-8")
    with pytest.raises(ValueError, match="non-standard JSON number"):
        validate_report(nonfinite, ROOT / "config.json")


@pytest.mark.parametrize("mutation", [
    lambda t: t["steps"][0]["communication_counters"].update(delivered=1),
    lambda t: t["steps"][0].update(active_agents=[1], failed_agents=[1]),
    lambda t: t["steps"][0]["risk_values"].update(aggregate_risk=2),
    lambda t: t.update(engine="unknown"),
    lambda t: t.update(steps=[]),
])
def test_trace_contract_rejects_cross_field_and_identity_violations(mutation) -> None:
    trace = _valid_trace()
    mutation(trace)
    assert validate_trace(trace)


def test_untrusted_inputs_are_not_mutated_by_scenario_validation() -> None:
    scenario = demo_scenario()
    before = copy.deepcopy(scenario)
    validate_scenario(scenario)
    assert scenario == before
