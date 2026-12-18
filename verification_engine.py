#!/usr/bin/env python3
"""Independent, fail-closed validator for versioned verification results."""
from __future__ import annotations
import hashlib, json, re
from typing import Any, Mapping

SCHEMA = "verification-result/1.0"
STATUSES = {"PASS", "FAIL", "REVIEW", "UNKNOWN", "NOT_APPLICABLE"}
_ID = re.compile(r"^[a-z][a-z0-9]*(?:[-_.][a-z0-9]+)*$")
class VerificationError(ValueError):
    def __init__(self, code: str, message: str, field: str | None = None):
        self.code, self.field = code, field
        super().__init__(message)

def input_sha256(value: Any) -> str:
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()

def validate_result(raw: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise VerificationError("RESULT_NOT_OBJECT", "verification result must be an object")
    required = {"schema", "run_id", "status", "rule_id", "input_sha256", "evidence", "assumptions"}
    if set(raw) != required:
        raise VerificationError("RESULT_KEYS_INVALID", "verification result keys must be exact")
    if raw["schema"] != SCHEMA or not isinstance(raw["run_id"], str) or len(raw["run_id"]) < 8:
        raise VerificationError("INVALID_RESULT_IDENTITY", "invalid schema or run_id")
    if raw["status"] not in STATUSES:
        raise VerificationError("INVALID_RESULT_STATUS", "unsupported verification status", "status")
    if not isinstance(raw["rule_id"], str) or _ID.fullmatch(raw["rule_id"]) is None:
        raise VerificationError("INVALID_RULE_ID", "invalid rule_id", "rule_id")
    if not isinstance(raw["input_sha256"], str) or re.fullmatch(r"[0-9a-f]{64}", raw["input_sha256"]) is None:
        raise VerificationError("INVALID_INPUT_HASH", "input_sha256 must be lowercase SHA-256", "input_sha256")
    evidence = raw["evidence"]
    if not isinstance(evidence, Mapping) or set(evidence) != {"complete", "summary"} or not isinstance(evidence["complete"], bool) or not isinstance(evidence["summary"], str):
        raise VerificationError("INVALID_EVIDENCE", "evidence must contain complete and summary", "evidence")
    if not isinstance(raw["assumptions"], list) or any(not isinstance(item, str) for item in raw["assumptions"]):
        raise VerificationError("INVALID_ASSUMPTIONS", "assumptions must be strings", "assumptions")
    if raw["status"] == "PASS" and not evidence["complete"]:
        raise VerificationError("PASS_WITH_INCOMPLETE_EVIDENCE", "PASS cannot be derived from incomplete evidence", "status")
    return {"schema": SCHEMA, "run_id": raw["run_id"], "status": raw["status"], "rule_id": raw["rule_id"], "input_sha256": raw["input_sha256"], "evidence": {"complete": evidence["complete"], "summary": evidence["summary"]}, "assumptions": list(raw["assumptions"])}

def make_result(run_id: str, status: str, rule_id: str, input_value: Any, *, complete: bool, summary: str, assumptions: list[str] | None = None) -> dict[str, Any]:
    return validate_result({"schema": SCHEMA, "run_id": run_id, "status": status, "rule_id": rule_id, "input_sha256": input_sha256(input_value), "evidence": {"complete": complete, "summary": summary}, "assumptions": assumptions or []})
