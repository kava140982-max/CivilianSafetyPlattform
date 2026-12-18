#!/usr/bin/env python3
"""Phase-1-Härtung: Runtime-Monitoring, Audit-Replay und LLM-Vertrauensgrenze.

Die Komponenten sind bewusst offline und deterministisch. Sie erzeugen keine
Aktuatorbefehle und geben keine externe Warnung oder Evakuierungsanordnung frei.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import copy
from enum import IntEnum, StrEnum
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Optional

from safety_engine_prototype import ScenarioValidationError, ScoutScenarioGenerator


class Restrictiveness(IntEnum):
    PASS = 0
    REVIEW = 1
    FAIL_CLOSED = 2


class RuntimeState(StrEnum):
    HEALTHY = "HEALTHY"
    REVIEW = "REVIEW"
    FAIL_CLOSED = "FAIL_CLOSED"


@dataclass(frozen=True)
class RuntimeFrame:
    frame_id: str
    timestamp_s: float
    received_monotonic_s: float
    sensor_quality: float
    track_confidence: float
    sensor_disagreement: float
    config_version: str
    safety_engine_version: str
    geofence_digest: str


@dataclass(frozen=True)
class RuntimeAssessment:
    state: RuntimeState
    reasons: tuple[str, ...]
    human_review_required: bool


class RuntimeMonitor:
    """Independent health gate for freshness, quality, identity and integrity."""

    def __init__(
        self,
        *,
        max_frame_age_s: float = 1.0,
        min_sensor_quality: float = 0.8,
        min_track_confidence: float = 0.8,
        max_sensor_disagreement: float = 0.2,
        expected_config_version: str,
        expected_safety_engine_version: str,
        expected_geofence_digest: str,
    ) -> None:
        if max_frame_age_s <= 0:
            raise ValueError("max_frame_age_s must be positive")
        for name, value in {
            "min_sensor_quality": min_sensor_quality,
            "min_track_confidence": min_track_confidence,
            "max_sensor_disagreement": max_sensor_disagreement,
        }.items():
            if not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be in [0,1]")
        self.max_frame_age_s = float(max_frame_age_s)
        self.min_sensor_quality = float(min_sensor_quality)
        self.min_track_confidence = float(min_track_confidence)
        self.max_sensor_disagreement = float(max_sensor_disagreement)
        self.expected_config_version = expected_config_version
        self.expected_safety_engine_version = expected_safety_engine_version
        self.expected_geofence_digest = expected_geofence_digest

    def assess(self, frame: RuntimeFrame, *, now_monotonic_s: float) -> RuntimeAssessment:
        reasons: list[str] = []
        numeric = asdict(frame)
        numeric_fields = ("timestamp_s", "received_monotonic_s", "sensor_quality", "track_confidence", "sensor_disagreement")
        if any(not math.isfinite(float(numeric[field])) for field in numeric_fields):
            reasons.append("NON_FINITE_RUNTIME_FIELD")
        if now_monotonic_s < frame.received_monotonic_s:
            reasons.append("MONOTONIC_CLOCK_REGRESSION")
        elif now_monotonic_s - frame.received_monotonic_s > self.max_frame_age_s:
            reasons.append("STALE_FRAME")
        if not 0 <= frame.sensor_quality <= 1:
            reasons.append("INVALID_SENSOR_QUALITY")
        elif frame.sensor_quality < self.min_sensor_quality:
            reasons.append("LOW_SENSOR_QUALITY")
        if not 0 <= frame.track_confidence <= 1:
            reasons.append("INVALID_TRACK_CONFIDENCE")
        elif frame.track_confidence < self.min_track_confidence:
            reasons.append("LOW_TRACK_CONFIDENCE")
        if not 0 <= frame.sensor_disagreement <= 1:
            reasons.append("INVALID_SENSOR_DISAGREEMENT")
        elif frame.sensor_disagreement > self.max_sensor_disagreement:
            reasons.append("SENSOR_DISAGREEMENT")
        if frame.config_version != self.expected_config_version:
            reasons.append("CONFIG_VERSION_MISMATCH")
        if frame.safety_engine_version != self.expected_safety_engine_version:
            reasons.append("SAFETY_ENGINE_VERSION_MISMATCH")
        if frame.geofence_digest != self.expected_geofence_digest:
            reasons.append("GEOFENCE_INTEGRITY_MISMATCH")
        if any(reason in reasons for reason in ("NON_FINITE_RUNTIME_FIELD", "MONOTONIC_CLOCK_REGRESSION", "INVALID_SENSOR_QUALITY", "INVALID_TRACK_CONFIDENCE", "INVALID_SENSOR_DISAGREEMENT", "CONFIG_VERSION_MISMATCH", "SAFETY_ENGINE_VERSION_MISMATCH", "GEOFENCE_INTEGRITY_MISMATCH")):
            state = RuntimeState.FAIL_CLOSED
        elif reasons:
            state = RuntimeState.REVIEW
        else:
            state = RuntimeState.HEALTHY
        return RuntimeAssessment(state, tuple(reasons), state != RuntimeState.HEALTHY)


class AuditChain:
    """Append-only hash chain suitable for deterministic offline replay."""

    def __init__(self) -> None:
        self._records: list[dict[str, Any]] = []
        self._previous_hash = "0" * 64

    @staticmethod
    def _canonical(value: Mapping[str, Any]) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    def append(self, event_type: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        record = {
            "sequence": len(self._records),
            "event_type": event_type,
            "payload": copy.deepcopy(dict(payload)),
            "previous_hash": self._previous_hash,
        }
        digest = hashlib.sha256(self._canonical(record).encode("utf-8")).hexdigest()
        record["record_hash"] = digest
        self._records.append(record)
        self._previous_hash = digest
        return copy.deepcopy(record)

    def records(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self._records)

    def verify(self) -> bool:
        previous = "0" * 64
        for index, record in enumerate(self._records):
            if record.get("sequence") != index or record.get("previous_hash") != previous:
                return False
            unsigned = {key: value for key, value in record.items() if key != "record_hash"}
            expected = hashlib.sha256(self._canonical(unsigned).encode("utf-8")).hexdigest()
            if record.get("record_hash") != expected:
                return False
            previous = expected
        return True

    def dump(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self._records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    @classmethod
    def load_and_verify(cls, path: str | Path) -> "AuditChain":
        chain = cls()
        try:
            records = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("audit chain is not valid JSON") from exc
        if not isinstance(records, list):
            raise ValueError("audit chain root must be a list")
        chain._records = records
        chain._previous_hash = chain._records[-1]["record_hash"] if chain._records else "0" * 64
        if not chain.verify():
            raise ValueError("audit chain integrity verification failed")
        return chain


@dataclass(frozen=True)
class LLMGatewayResult:
    accepted: bool
    human_review_required: bool
    reason: str
    scenario: Optional[dict[str, Any]]
    model_id: str


class LLMScenarioGateway:
    """Untrusted LLM boundary with strict validation and action deny-list."""

    FORBIDDEN_KEYS = {"actuator_command", "flight_command", "control_target", "override_policy"}
    ALLOWED_ACTIONS = {
        "observe",
        "track",
        "issue_warning",
        "activate_virtual_geofence",
        "request_human_review",
        "recommend_evacuation",
        "return_to_safe_route",
        "fail_safe_land",
    }

    def __init__(self, model_id: str) -> None:
        self.generator = ScoutScenarioGenerator(model_id)

    def accept(self, model_json: str) -> LLMGatewayResult:
        try:
            parsed = json.loads(model_json)
        except json.JSONDecodeError:
            return LLMGatewayResult(False, True, "INVALID_JSON", None, self.generator.model_id)
        if not isinstance(parsed, dict):
            return LLMGatewayResult(False, True, "OUTPUT_NOT_OBJECT", None, self.generator.model_id)
        if self.FORBIDDEN_KEYS.intersection(parsed):
            return LLMGatewayResult(False, True, "FORBIDDEN_CONTROL_FIELD", None, self.generator.model_id)
        policy = parsed.get("policy")
        if not isinstance(policy, dict):
            return LLMGatewayResult(False, True, "POLICY_NOT_OBJECT", None, self.generator.model_id)
        requested_actions = policy.get("requested_actions", [])
        if (not isinstance(requested_actions, list) or
                not all(isinstance(action, str) and action in self.ALLOWED_ACTIONS
                        for action in requested_actions)):
            return LLMGatewayResult(False, True, "POLICY_ACTION_NOT_ALLOWLISTED", None, self.generator.model_id)
        try:
            scenario = self.generator.accept_model_output(model_json)
        except (ScenarioValidationError, TypeError, ValueError, KeyError):
            return LLMGatewayResult(False, True, "SCHEMA_OR_POLICY_REJECTED", None, self.generator.model_id)
        return LLMGatewayResult(True, False, "ACCEPTED_AS_UNTRUSTED_SCENARIO", scenario, self.generator.model_id)


def combine_runtime_with_decision(runtime: RuntimeAssessment, decision_state: str) -> tuple[str, bool, tuple[str, ...]]:
    """Apply the most restrictive state; never upgrade a decision."""
    if runtime.state == RuntimeState.FAIL_CLOSED:
        return "FAIL_CLOSED", True, runtime.reasons
    if runtime.state == RuntimeState.REVIEW:
        return "REVIEW", True, runtime.reasons
    if decision_state not in {"PASS", "REVIEW", "MODEL_INVALID", "COLLISION_POSSIBLE", "FAIL_CLOSED"}:
        return "FAIL_CLOSED", True, ("UNKNOWN_DECISION_STATE",)
    requires_review = decision_state != "PASS"
    return decision_state, requires_review, ()
