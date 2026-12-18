#!/usr/bin/env python3
"""Phase 2: Security-/Privacy-Baseline ohne Netzwerk, Geheimnisse oder Rohmedien."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Mapping


FORBIDDEN_SECRET_KEYS = {
    "password", "passwd", "secret", "token", "api_key", "private_key",
    "access_token", "refresh_token", "credential",
}
PERSONAL_DATA_KEYS = {
    "name", "email", "phone", "address", "face_embedding", "biometric_template",
    "license_plate", "device_identifier", "person_id", "raw_image", "image_bytes",
    "raw_video", "audio", "voiceprint", "gps_track_person",
}
MINIMISED_EVENT_KEYS = {
    "event_id", "timestamp_s", "zone_id", "risk_state", "confidence_band",
    "sensor_quality_band", "human_review_required", "retention_class",
}


class SecurityConfigurationError(ValueError):
    pass


class PrivacyViolation(ValueError):
    pass


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _walk_keys(value: Any, path: str = ""):
    if isinstance(value, Mapping):
        for key, child in value.items():
            key_lower = str(key).lower()
            yield path + str(key), key_lower
            yield from _walk_keys(child, path + str(key) + ".")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _walk_keys(child, path + f"{index}.")


def load_secure_config(path: str | Path) -> dict[str, Any]:
    """Load a configuration only if civilian safety invariants are explicit."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SecurityConfigurationError("configuration is not valid JSON") from exc
    if not isinstance(data, dict):
        raise SecurityConfigurationError("configuration must be an object")
    for location, key in _walk_keys(data):
        if key in FORBIDDEN_SECRET_KEYS or any(
            marker in key for marker in ("password", "secret", "token", "credential", "private_key", "api_key")
        ):
            raise SecurityConfigurationError(f"secret-like configuration key forbidden: {location}")
    policy = data.get("safety_policy")
    if not isinstance(policy, dict):
        raise SecurityConfigurationError("safety_policy is required")
    required_true = {"no_physical_interception", "no_target_control", "no_weaponization", "crowd_protection_priority"}
    missing = required_true - set(policy)
    if missing or any(policy.get(key) is not True for key in required_true):
        raise SecurityConfigurationError("all civilian safety policy flags must be explicitly true")
    if data.get("agents", 0) <= 0 or data.get("simulation_duration_s", 0) <= 0:
        raise SecurityConfigurationError("invalid simulation bounds")
    return data


def minimise_event(event: Mapping[str, Any]) -> dict[str, Any]:
    """Return only an allowlisted, non-identifying event representation."""
    violations = []
    for location, key in _walk_keys(event):
        if key in PERSONAL_DATA_KEYS or key.startswith("raw_"):
            violations.append(location)
    if violations:
        raise PrivacyViolation("personal or raw-media field rejected: " + ", ".join(violations))
    result = {key: event[key] for key in MINIMISED_EVENT_KEYS if key in event}
    if not result.get("event_id") or "timestamp_s" not in result:
        raise PrivacyViolation("event_id and timestamp_s are required for auditability")
    result["privacy_mode"] = "MINIMISED_NO_PERSONAL_DATA"
    return result


def redact_for_llm(payload: Mapping[str, Any]) -> dict[str, Any]:
    """Allow only synthetic, non-personal scenario fields to reach an LLM."""
    for location, key in _walk_keys(payload):
        if key in PERSONAL_DATA_KEYS or key.startswith("raw_"):
            raise PrivacyViolation("LLM payload contains personal or raw-media field: " + location)
    return json.loads(json.dumps(payload))


def build_sbom(root: str | Path, requirements_file: str | Path = "requirements-production.txt") -> dict[str, Any]:
    """Create a deterministic lightweight SBOM for source and declared packages."""
    root_path = Path(root)
    components = []
    requirements_files = [requirements_file]
    if Path(requirements_file).name != "requirements-test.txt":
        requirements_files.append("requirements-test.txt")
    for requirements_name in requirements_files:
        req_path = root_path / requirements_name
        if not req_path.is_file():
            continue
        for line in req_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.match(r"^([A-Za-z0-9_.-]+)", line)
            if not match:
                continue
            package = match.group(1)
            constraint = line[len(package):].strip()
            components.append({"type": "library", "name": package, "version_constraint": constraint})
    source_files = []
    tracked_suffixes = {".py", ".jl", ".json", ".toml"}
    excluded_dirs = {".git", ".venv", "venv", ".pytest_cache", "__pycache__", ".mypy_cache", ".mutants", ".hypothesis", "node_modules"}
    for path in sorted(root_path.rglob("*")):
        if any(part in excluded_dirs for part in path.relative_to(root_path).parts):
            continue
        if not path.is_file() or path.suffix.lower() not in tracked_suffixes:
            continue
        relative_name = path.relative_to(root_path).as_posix()
        if relative_name in {
            "sbom_phase2.json", "release_manifest.json", "coverage.json",
            "report.json", "report-first.json", "broad_phase_grid_benchmark.json",
            "cross_replay.json", "julia-trace.json", "julia-trace-first.json",
            "julia-trace-provenance.json", "python-trace.json",
            "julia-python-deviation.json", "cross-engine-parity.json",
        }:
            continue
        source_files.append({"type": "file", "name": relative_name, "sha256": sha256_file(path)})
    return {
        "bomFormat": "CycloneDX-lite",
        "specVersion": "1.5",
        "metadata": {"component": {"type": "application", "name": "civilian-safety-benchmark"}},
        "components": sorted(components, key=lambda item: item["name"].lower()),
        "source_artifacts": source_files,
    }


@dataclass(frozen=True)
class IncidentRecord:
    incident_id: str
    severity: str
    category: str
    detected_at: str
    containment_required: bool
    status: str = "OPEN"

    def validate(self) -> None:
        if self.severity not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
            raise ValueError("invalid severity")
        if self.status not in {"OPEN", "CONTAINED", "RECOVERED", "CLOSED"}:
            raise ValueError("invalid incident status")
        if not self.incident_id or not self.category or not self.detected_at:
            raise ValueError("incident identity fields required")


def verify_digest(path: str | Path, expected_sha256: str) -> bool:
    return sha256_file(path).lower() == expected_sha256.lower()
