#!/usr/bin/env python3
"""Fail-closed registry for declarative assurance-module manifests.

Manifests describe contracts and capabilities. This module never imports or
executes a manifest entrypoint. Execution belongs to a later, separately
reviewed orchestrator.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import re
from typing import Any, Mapping


MANIFEST_SCHEMA = "civilian-assurance-module-manifest/1.0"
_MODULE_ID = re.compile(r"^[a-z][a-z0-9]*(?:[-_.][a-z0-9]+)*$")
_SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
_REQUIRED_KEYS = {
    "schema", "module_id", "version", "domain", "capabilities",
    "entrypoint", "input_contract", "output_contract",
}
_CONTRACT_KEYS = {"schema", "version"}


class ModuleManifestError(ValueError):
    """Structured, fail-closed manifest or authorization error."""

    def __init__(self, code: str, message: str, *, field: str | None = None) -> None:
        self.code = code
        self.field = field
        super().__init__(message)


def _error(code: str, message: str, field: str | None = None) -> ModuleManifestError:
    return ModuleManifestError(code, message, field=field)


def _require_string(value: Any, field: str, *, pattern: re.Pattern[str] | None = None) -> str:
    if not isinstance(value, str) or not value:
        raise _error("INVALID_FIELD_TYPE", f"{field} must be a non-empty string", field)
    if pattern is not None and pattern.fullmatch(value) is None:
        raise _error("INVALID_FIELD_FORMAT", f"{field} has an invalid format", field)
    return value


def _validate_contract(value: Any, field: str) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise _error("INVALID_CONTRACT", f"{field} must be an object", field)
    if set(value) != _CONTRACT_KEYS:
        raise _error("INVALID_CONTRACT", f"{field} keys must be exactly {sorted(_CONTRACT_KEYS)}", field)
    return {
        "schema": _require_string(value["schema"], f"{field}.schema"),
        "version": _require_string(value["version"], f"{field}.version", pattern=_SEMVER),
    }


def validate_manifest(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and normalize a manifest without executing its entrypoint."""
    if not isinstance(raw, Mapping):
        raise _error("MANIFEST_NOT_OBJECT", "manifest root must be an object")
    if set(raw) != _REQUIRED_KEYS:
        missing = sorted(_REQUIRED_KEYS - set(raw))
        extra = sorted(set(raw) - _REQUIRED_KEYS)
        details = []
        if missing:
            details.append("missing=" + ",".join(missing))
        if extra:
            details.append("unknown=" + ",".join(extra))
        raise _error("MANIFEST_KEYS_INVALID", "manifest keys are not exact: " + "; ".join(details))
    if raw["schema"] != MANIFEST_SCHEMA:
        raise _error("UNSUPPORTED_MANIFEST_SCHEMA", f"schema must be {MANIFEST_SCHEMA!r}", "schema")

    module_id = _require_string(raw["module_id"], "module_id", pattern=_MODULE_ID)
    version = _require_string(raw["version"], "version", pattern=_SEMVER)
    domain = _require_string(raw["domain"], "domain", pattern=_MODULE_ID)
    entrypoint = _require_string(raw["entrypoint"], "entrypoint")

    capabilities = raw["capabilities"]
    if (not isinstance(capabilities, list) or not capabilities or
            any(not isinstance(item, str) or not item for item in capabilities)):
        raise _error("INVALID_CAPABILITIES", "capabilities must be a non-empty list of strings", "capabilities")
    if len(capabilities) != len(set(capabilities)):
        raise _error("DUPLICATE_CAPABILITY", "capabilities must be unique", "capabilities")
    if any(_MODULE_ID.fullmatch(item) is None for item in capabilities):
        raise _error("INVALID_CAPABILITY_FORMAT", "capability names have an invalid format", "capabilities")

    return {
        "schema": MANIFEST_SCHEMA,
        "module_id": module_id,
        "version": version,
        "domain": domain,
        "capabilities": sorted(capabilities),
        "entrypoint": entrypoint,
        "input_contract": _validate_contract(raw["input_contract"], "input_contract"),
        "output_contract": _validate_contract(raw["output_contract"], "output_contract"),
    }


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _error("DUPLICATE_JSON_KEY", f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Load a JSON manifest with duplicate-key rejection and strict validation."""
    try:
        raw = json.loads(
            Path(path).read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=lambda value: (_ for _ in ()).throw(
                _error("NONSTANDARD_JSON_NUMBER", f"non-standard JSON number: {value}")
            ),
        )
    except ModuleManifestError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise _error("INVALID_MANIFEST_JSON", "manifest is not valid UTF-8 JSON") from exc
    return validate_manifest(raw)


class ModuleRegistry:
    """Default-deny registry for validated, declarative module manifests."""

    def __init__(self, allowed_capabilities: set[str] | frozenset[str]) -> None:
        if not isinstance(allowed_capabilities, (set, frozenset)):
            raise _error("INVALID_REGISTRY_POLICY", "allowed_capabilities must be a set")
        if any(not isinstance(item, str) or not item for item in allowed_capabilities):
            raise _error("INVALID_REGISTRY_POLICY", "allowed capabilities must be non-empty strings")
        self._allowed_capabilities = frozenset(allowed_capabilities)
        self._manifests: dict[str, dict[str, Any]] = {}

    @property
    def allowed_capabilities(self) -> frozenset[str]:
        return self._allowed_capabilities

    def register(self, manifest: Mapping[str, Any]) -> dict[str, Any]:
        normalized = validate_manifest(manifest)
        module_id = normalized["module_id"]
        if module_id in self._manifests:
            raise _error("DUPLICATE_MODULE", f"module already registered: {module_id}", "module_id")
        unknown = sorted(set(normalized["capabilities"]) - self._allowed_capabilities)
        if unknown:
            raise _error(
                "CAPABILITY_NOT_ALLOWLISTED",
                f"module requests capabilities not allowlisted: {', '.join(unknown)}",
                "capabilities",
            )
        self._manifests[module_id] = deepcopy(normalized)
        return deepcopy(normalized)

    def register_path(self, path: str | Path) -> dict[str, Any]:
        return self.register(load_manifest(path))

    def resolve(self, module_id: str) -> dict[str, Any]:
        if module_id not in self._manifests:
            raise _error("MODULE_NOT_REGISTERED", f"module is not registered: {module_id}", "module_id")
        return deepcopy(self._manifests[module_id])

    def authorize(self, module_id: str, requested_capabilities: set[str] | frozenset[str]) -> dict[str, Any]:
        manifest = self.resolve(module_id)
        if not isinstance(requested_capabilities, (set, frozenset)):
            raise _error("INVALID_CAPABILITY_REQUEST", "requested_capabilities must be a set")
        if any(not isinstance(item, str) or not item for item in requested_capabilities):
            raise _error("INVALID_CAPABILITY_REQUEST", "requested capabilities must be non-empty strings")
        declared = set(manifest["capabilities"])
        denied = sorted(set(requested_capabilities) - declared)
        if denied:
            raise _error(
                "CAPABILITY_NOT_DECLARED",
                f"module did not declare requested capabilities: {', '.join(denied)}",
                "capabilities",
            )
        return deepcopy(manifest)

    def list_modules(self) -> tuple[str, ...]:
        return tuple(sorted(self._manifests))
