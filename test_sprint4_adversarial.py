import base64
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from evidence_bundle import EvidenceBundleError, create_bundle, validate_bundle, validate_bundle_security
from module_registry import ModuleManifestError, validate_manifest
from signed_manifest import SignatureError, private_key_bytes, public_key_bytes, sign_manifest, verify_signed_manifest
from verification_engine import VerificationError, make_result, input_sha256, validate_result

ROOT = Path(__file__).parent

def manifest():
    return json.loads((ROOT / "manifests/civilian-safety-reference-1.0.json").read_text())

def result(status="UNKNOWN", complete=False, input_value=None):
    return make_result("run-sprint4", status, "safe-state", {"x": 1} if input_value is None else input_value, complete=complete, summary="tested")

def test_manifest_mutation_is_rejected():
    mutated = manifest(); mutated["capabilities"] = ["offline-simulation", "offline-simulation"]
    with pytest.raises(ModuleManifestError): validate_manifest(mutated)
    mutated = manifest(); mutated["unexpected"] = "attacker"
    with pytest.raises(ModuleManifestError): validate_manifest(mutated)

def test_signed_manifest_binds_manifest_key_and_release():
    private = Ed25519PrivateKey.generate(); signed = sign_manifest(manifest(), "release-key", private, release_id="release-1.0.0")
    assert verify_signed_manifest(signed, {"release-key": public_key_bytes(private.public_key())}, allowed_releases={"release-1.0.0"})["module_id"] == "civilian-safety-reference"
    changed = copy.deepcopy(signed); changed["manifest"]["version"] = "9.9.9"
    with pytest.raises(SignatureError) as exc: verify_signed_manifest(changed, {"release-key": public_key_bytes(private.public_key())}, allowed_releases={"release-1.0.0"})
    assert exc.value.code == "MANIFEST_DIGEST_MISMATCH"
    with pytest.raises(SignatureError): verify_signed_manifest(signed, {"release-key": public_key_bytes(private.public_key())}, allowed_releases={"release-2.0.0"})

def test_verification_mutations_fail_closed():
    valid = result("UNKNOWN", False)
    for mutation in (lambda x: x.update(status="PASS"), lambda x: x.update(status="FAIL", evidence={"complete": True, "summary": "changed"}), lambda x: x.update(status="PASS", input_sha256="0" * 64)):
        candidate = copy.deepcopy(valid); mutation(candidate)
        if candidate["status"] == "PASS":
            with pytest.raises(VerificationError): validate_result(candidate)
        else:
            assert validate_result(candidate)["status"] == "FAIL"

def test_duplicate_and_contradictory_results_rejected(tmp_path):
    data = {"x": 1}; (tmp_path / "input.json").write_text(json.dumps(data, sort_keys=True, separators=(",", ":")))
    good = make_result("run-sprint4", "PASS", "safe-state", data, complete=True, summary="tested")
    duplicate = {"schema": "evidence-bundle/1.0", "run_id": "run-sprint4", "created_at": "now", "artifacts": [{"path":"input.json", "role":"input", "sha256": input_sha256(data), "size": (tmp_path / "input.json").stat().st_size}], "verification_results": [good, good]}
    with pytest.raises(EvidenceBundleError) as exc: validate_bundle_security(duplicate, tmp_path, required_roles={"input"}, require_input_binding=True)
    assert exc.value.code == "DUPLICATE_RESULT"
    contradictory = copy.deepcopy(duplicate); contradictory["verification_results"] = [good, dict(good, run_id="run-other", status="FAIL")]
    with pytest.raises(EvidenceBundleError) as exc: validate_bundle(contradictory, tmp_path)
    assert exc.value.code == "CONTRADICTORY_RESULTS"

def test_symlink_and_role_attacks_rejected(tmp_path):
    target = tmp_path / "outside.txt"; target.write_text("secret")
    link = tmp_path / "input.json"
    try: link.symlink_to(target)
    except OSError: pytest.skip("symlinks unavailable")
    with pytest.raises(EvidenceBundleError) as exc: create_bundle(tmp_path, "run-sprint4", [result()], created_at="now")
    assert exc.value.code == "SYMLINK_ARTIFACT"

def test_independent_evaluator_rejects_unbound_pass(tmp_path):
    payload = {"schema":"evidence-bundle/1.0","run_id":"run-sprint4","created_at":"now","artifacts":[],"verification_results":[result("PASS", True)]}
    proc = subprocess.run([sys.executable, str(ROOT / "independent_evaluator.py")], input=json.dumps(payload), text=True, capture_output=True)
    assert proc.returncode != 0
    assert "input hash not bound" in proc.stdout

def test_independent_evaluator_accepts_bound_pass(tmp_path):
    data = {"x": 1}; path = tmp_path / "input.json"; encoded = json.dumps(data, sort_keys=True, separators=(",", ":")); path.write_text(encoded)
    good = make_result("run-sprint4", "PASS", "safe-state", data, complete=True, summary="tested")
    payload = {"schema":"evidence-bundle/1.0","run_id":"run-sprint4","created_at":"now","artifacts":[{"path":"input.json","role":"input","sha256":input_sha256(data),"size":path.stat().st_size}],"verification_results":[good]}
    proc = subprocess.run([sys.executable, str(ROOT / "independent_evaluator.py")], input=json.dumps(payload), text=True, capture_output=True)
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["evaluated_independently"] is True
