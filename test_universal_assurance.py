import copy
import json
from pathlib import Path

import pytest

from evidence_bundle import EvidenceBundleError, create_bundle, validate_bundle
from failure_injection import FailureInjectionError, normalize_combination, normalize_injection
from universal_scenario import ScenarioContractError, adapt_civilian_scenario, normalize_scenario, scenario_sha256
from verification_engine import VerificationError, make_result, validate_result

ROOT = Path(__file__).parent

def injection(i="latency-1"):
    return {"schema": "failure-injection/1.0", "injection_id": i, "class": "network", "parameters": {"latency_ms": 50}, "seed": 7, "expected_effect": "delayed delivery", "status": "UNKNOWN"}

def scenario():
    return {"schema":"universal-scenario/1.0","scenario_id":"demo-1","domain":"custom","version":"1.0.0","seed":42,"agents":[{"agent_id":"agent-b","type":"test","initial_state":{}},{"agent_id":"agent-a","type":"test","initial_state":{}}],"environment":{},"timeline":{"start_s":0,"step_s":0.1,"horizon_s":1},"constraints":[],"fault_model":{"injections":[injection()]},"invariants":[{"rule_id":"safe-state","description":"state remains safe","severity":"critical"}],"expected_outcomes":[{"outcome_id":"complete","expected_status":"PASS"}]}

def test_scenario_normalizes_and_is_deterministic():
    raw = scenario(); before = copy.deepcopy(raw)
    normalized = normalize_scenario(raw)
    assert normalized["agents"][0]["agent_id"] == "agent-a"
    assert raw == before
    assert scenario_sha256(raw) == scenario_sha256(normalized)

def test_scenario_rejects_unknown_fields_and_bad_time():
    raw = scenario(); raw["unexpected"] = True
    with pytest.raises(ScenarioContractError) as exc: normalize_scenario(raw)
    assert exc.value.code == "SCENARIO_KEYS_INVALID"
    raw = scenario(); raw["timeline"]["horizon_s"] = 0
    with pytest.raises(ScenarioContractError): normalize_scenario(raw)

def test_injection_combination_is_sorted_and_unique():
    result = normalize_combination([injection("z"), injection("a")])
    assert [item["injection_id"] for item in result] == ["a", "z"]
    with pytest.raises(FailureInjectionError): normalize_combination([injection("a"), injection("a")])

def test_civilian_adapter_maps_canonical_scenario():
    canonical = json.loads((ROOT / "examples/canonical_trace_scenario.json").read_text())
    mapped = adapt_civilian_scenario(canonical)
    assert mapped["domain"] == "civilian-safety"
    assert mapped["schema"] == "universal-scenario/1.0"
    assert mapped["agents"]

def test_verification_never_passes_with_incomplete_evidence():
    with pytest.raises(VerificationError) as exc:
        make_result("run-123456", "PASS", "safe-state", {"x": 1}, complete=False, summary="missing")
    assert exc.value.code == "PASS_WITH_INCOMPLETE_EVIDENCE"

def test_verification_result_hash_and_status():
    result = make_result("run-123456", "UNKNOWN", "safe-state", {"x": 1}, complete=False, summary="not evaluated")
    assert len(result["input_sha256"]) == 64
    assert validate_result(result) == result

def test_evidence_bundle_detects_tampering(tmp_path):
    artifact = tmp_path / "input.json"; artifact.write_text('{"value": 1}\n')
    result = make_result("run-123456", "UNKNOWN", "safe-state", {"x": 1}, complete=False, summary="not evaluated")
    bundle = create_bundle(tmp_path, "run-123456", [result], created_at="2026-12-18T20:00:00Z")
    assert validate_bundle(bundle, tmp_path)["run_id"] == "run-123456"
    artifact.write_text('{"value": 2}\n')
    with pytest.raises(EvidenceBundleError) as exc: validate_bundle(bundle, tmp_path)
    assert exc.value.code == "ARTIFACT_INTEGRITY_FAILED"

def test_evidence_bundle_rejects_path_traversal():
    result = make_result("run-123456", "UNKNOWN", "safe-state", {"x": 1}, complete=False, summary="not evaluated")
    bundle = {"schema":"evidence-bundle/1.0","run_id":"run-123456","created_at":"now","artifacts":[{"path":"../secret","role":"x","sha256":"0"*64,"size":0}],"verification_results":[result]}
    with pytest.raises(EvidenceBundleError) as exc: validate_bundle(bundle)
    assert exc.value.code == "INVALID_ARTIFACT_PATH"
