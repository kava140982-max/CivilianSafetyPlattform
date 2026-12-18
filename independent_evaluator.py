#!/usr/bin/env python3
"""Independent evaluator: reads only JSON contracts from stdin and emits a verdict."""
from __future__ import annotations
import hashlib, json, re, sys
from typing import Any

STATUSES = {"PASS", "FAIL", "REVIEW", "UNKNOWN", "NOT_APPLICABLE"}
_SHA = re.compile(r"^[0-9a-f]{64}$")

def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()

def evaluate(bundle: Any) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(bundle, dict) or set(bundle) != {"schema", "run_id", "created_at", "artifacts", "verification_results"}:
        return {"status": "FAIL", "errors": ["bundle shape invalid"]}
    if bundle["schema"] != "evidence-bundle/1.0": errors.append("unsupported bundle schema")
    artifacts = bundle["artifacts"]
    if not isinstance(artifacts, list) or not artifacts: errors.append("bundle has no artifacts")
    artifact_hashes: set[str] = set(); artifact_paths: set[str] = set(); roles: set[str] = set()
    for item in artifacts if isinstance(artifacts, list) else []:
        if not isinstance(item, dict) or set(item) != {"path", "role", "sha256", "size"}: errors.append("artifact shape invalid"); continue
        path, digest = item["path"], item["sha256"]
        if not isinstance(path, str) or not path or path.startswith("/") or ".." in path.split("/") or path in artifact_paths: errors.append("artifact path identity invalid")
        if not isinstance(digest, str) or not _SHA.fullmatch(digest): errors.append("artifact hash invalid")
        if not isinstance(item["role"], str) or not item["role"]: errors.append("artifact role invalid")
        artifact_paths.add(path); artifact_hashes.add(digest); roles.add(item.get("role"))
    results = bundle["verification_results"]
    identities: set[tuple[str, str]] = set(); statuses: dict[str, set[str]] = {}
    if not isinstance(results, list) or not results: errors.append("bundle has no verification results")
    for result in results if isinstance(results, list) else []:
        if not isinstance(result, dict): errors.append("result is not an object"); continue
        required = {"schema", "run_id", "status", "rule_id", "input_sha256", "evidence", "assumptions"}
        if set(result) != required: errors.append("result shape invalid"); continue
        identity = (result.get("run_id"), result.get("rule_id"))
        if identity in identities: errors.append("duplicate result identity")
        identities.add(identity); statuses.setdefault(result.get("rule_id"), set()).add(result.get("status"))
        if result.get("schema") != "verification-result/1.0" or result.get("status") not in STATUSES: errors.append("result schema or status invalid")
        if not isinstance(result.get("input_sha256"), str) or not _SHA.fullmatch(result["input_sha256"]): errors.append("input hash invalid")
        evidence = result.get("evidence")
        if not isinstance(evidence, dict) or set(evidence) != {"complete", "summary"} or not isinstance(evidence.get("complete"), bool): errors.append("evidence invalid")
        if result.get("status") == "PASS" and (not isinstance(evidence, dict) or evidence.get("complete") is not True): errors.append("PASS lacks complete evidence")
        if isinstance(evidence, dict) and evidence.get("complete") is True:
            if "input" not in roles: errors.append("PASS lacks input artifact role")
            if result.get("input_sha256") not in artifact_hashes: errors.append("input hash not bound to artifact")
    if any(len(values) > 1 for values in statuses.values()): errors.append("contradictory result statuses")
    return {"status": "PASS" if not errors else "FAIL", "errors": sorted(set(errors)), "evaluated_independently": True, "artifact_roles": sorted(role for role in roles if isinstance(role, str))}

def main() -> int:
    try: value = json.load(sys.stdin); verdict = evaluate(value)
    except Exception as exc: verdict = {"status": "FAIL", "errors": [f"evaluator input error: {type(exc).__name__}"]}
    json.dump(verdict, sys.stdout, sort_keys=True); sys.stdout.write("\n")
    return 0 if verdict["status"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
