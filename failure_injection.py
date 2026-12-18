#!/usr/bin/env python3
"""Serializable, deterministic failure injections for assurance scenarios."""
from __future__ import annotations
from copy import deepcopy
import re
from typing import Any, Mapping

SCHEMA = "failure-injection/1.0"
_CLASSES = {"network", "agent", "data", "time", "resource", "interface"}
_STATUSES = {"PASS", "FAIL", "REVIEW", "UNKNOWN", "NOT_APPLICABLE"}
_ID = re.compile(r"^[a-z][a-z0-9]*(?:[-_.][a-z0-9]+)*$")
class FailureInjectionError(ValueError):
    def __init__(self, code: str, message: str, field: str | None = None):
        self.code, self.field = code, field
        super().__init__(message)

def normalize_injection(raw: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise FailureInjectionError("INJECTION_NOT_OBJECT", "injection must be an object")
    required = {"schema", "injection_id", "class", "parameters", "seed", "expected_effect", "status"}
    if set(raw) != required:
        raise FailureInjectionError("INJECTION_KEYS_INVALID", "injection keys must be exact")
    if raw["schema"] != SCHEMA or not isinstance(raw["injection_id"], str) or _ID.fullmatch(raw["injection_id"]) is None:
        raise FailureInjectionError("INVALID_INJECTION_IDENTITY", "unsupported schema or injection_id", "injection_id")
    if raw["class"] not in _CLASSES:
        raise FailureInjectionError("INVALID_INJECTION_CLASS", "unsupported injection class", "class")
    if not isinstance(raw["parameters"], Mapping) or len(raw["parameters"]) > 32:
        raise FailureInjectionError("INVALID_INJECTION_PARAMETERS", "parameters must be a bounded object", "parameters")
    if isinstance(raw["seed"], bool) or not isinstance(raw["seed"], int):
        raise FailureInjectionError("INVALID_INJECTION_SEED", "seed must be an integer", "seed")
    if not isinstance(raw["expected_effect"], str) or not raw["expected_effect"]:
        raise FailureInjectionError("INVALID_EXPECTED_EFFECT", "expected_effect must be non-empty", "expected_effect")
    if raw["status"] not in _STATUSES:
        raise FailureInjectionError("INVALID_INJECTION_STATUS", "unsupported status", "status")
    return {"schema": SCHEMA, "injection_id": raw["injection_id"], "class": raw["class"], "parameters": deepcopy(dict(raw["parameters"])), "seed": raw["seed"], "expected_effect": raw["expected_effect"], "status": raw["status"]}

def normalize_combination(injections: list[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if not isinstance(injections, list) or not injections or len(injections) > 64:
        raise FailureInjectionError("INVALID_COMBINATION", "combination must contain 1..64 injections")
    result = [normalize_injection(item) for item in injections]
    ids = [item["injection_id"] for item in result]
    if len(ids) != len(set(ids)):
        raise FailureInjectionError("DUPLICATE_INJECTION", "combination IDs must be unique")
    return sorted(result, key=lambda item: item["injection_id"])
