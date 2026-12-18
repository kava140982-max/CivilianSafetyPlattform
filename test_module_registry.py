from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from module_registry import (
    MANIFEST_SCHEMA,
    ModuleManifestError,
    ModuleRegistry,
    load_manifest,
    validate_manifest,
)

ROOT = Path(__file__).resolve().parent


def manifest() -> dict:
    return {
        "schema": MANIFEST_SCHEMA,
        "module_id": "demo-module",
        "version": "1.0.0",
        "domain": "custom",
        "capabilities": ["offline-simulation", "trace-export"],
        "entrypoint": "demo:run",
        "input_contract": {"schema": "demo-input", "version": "1.0.0"},
        "output_contract": {"schema": "demo-output", "version": "1.0.0"},
    }


def assert_code(operation, code: str) -> None:
    with pytest.raises(ModuleManifestError) as caught:
        operation()
    assert caught.value.code == code


def test_valid_manifest_is_normalized_without_execution() -> None:
    raw = manifest()
    raw["capabilities"] = ["trace-export", "offline-simulation"]
    result = validate_manifest(raw)
    assert result["capabilities"] == ["offline-simulation", "trace-export"]
    assert result["entrypoint"] == "demo:run"
    assert raw["capabilities"] == ["trace-export", "offline-simulation"]


@pytest.mark.parametrize("mutation, code", [
    (lambda x: x.pop("schema"), "MANIFEST_KEYS_INVALID"),
    (lambda x: x.update(unknown=True), "MANIFEST_KEYS_INVALID"),
    (lambda x: x.update(schema="other/1.0"), "UNSUPPORTED_MANIFEST_SCHEMA"),
    (lambda x: x.update(module_id=""), "INVALID_FIELD_TYPE"),
    (lambda x: x.update(module_id="Demo_Module"), "INVALID_FIELD_FORMAT"),
    (lambda x: x.update(version="1.0"), "INVALID_FIELD_FORMAT"),
    (lambda x: x.update(domain="Custom Domain"), "INVALID_FIELD_FORMAT"),
    (lambda x: x.update(entrypoint=""), "INVALID_FIELD_TYPE"),
])
def test_manifest_identity_and_shape_boundaries_are_fail_closed(mutation, code: str) -> None:
    raw = manifest()
    mutation(raw)
    assert_code(lambda: validate_manifest(raw), code)


@pytest.mark.parametrize("capabilities, code", [
    ([], "INVALID_CAPABILITIES"),
    (["trace-export", "trace-export"], "DUPLICATE_CAPABILITY"),
    (["Trace-Export"], "INVALID_CAPABILITY_FORMAT"),
    ([1], "INVALID_CAPABILITIES"),
    ("trace-export", "INVALID_CAPABILITIES"),
])
def test_capability_shape_is_strict(capabilities, code: str) -> None:
    raw = manifest()
    raw["capabilities"] = capabilities
    assert_code(lambda: validate_manifest(raw), code)


@pytest.mark.parametrize("field", ["input_contract", "output_contract"])
def test_contracts_reject_missing_extra_and_wrong_types(field: str) -> None:
    invalid_values = (
        (None, "INVALID_CONTRACT"),
        ([], "INVALID_CONTRACT"),
        ({"schema": "x"}, "INVALID_CONTRACT"),
        ({"schema": "x", "version": "1.0.0", "extra": True}, "INVALID_CONTRACT"),
        ({"schema": "x", "version": "1"}, "INVALID_FIELD_FORMAT"),
    )
    for value, code in invalid_values:
        raw = manifest()
        raw[field] = value
        assert_code(lambda raw=raw: validate_manifest(raw), code)


def test_registry_defaults_to_deny_unknown_capabilities() -> None:
    registry = ModuleRegistry({"offline-simulation", "trace-export"})
    raw = manifest()
    raw["capabilities"] = ["network-egress"]
    assert_code(lambda: registry.register(raw), "CAPABILITY_NOT_ALLOWLISTED")
    assert registry.list_modules() == ()


def test_registry_rejects_duplicate_module_ids() -> None:
    registry = ModuleRegistry({"offline-simulation", "trace-export"})
    registry.register(manifest())
    assert_code(lambda: registry.register(manifest()), "DUPLICATE_MODULE")


def test_registry_rejects_invalid_policy_type() -> None:
    assert_code(lambda: ModuleRegistry(["offline-simulation"]), "INVALID_REGISTRY_POLICY")
    assert_code(lambda: ModuleRegistry({""}), "INVALID_REGISTRY_POLICY")


def test_registry_rejects_unknown_module_resolution() -> None:
    registry = ModuleRegistry({"offline-simulation"})
    assert_code(lambda: registry.resolve("missing-module"), "MODULE_NOT_REGISTERED")


def test_registry_authorization_requires_declared_capabilities() -> None:
    registry = ModuleRegistry({"offline-simulation", "trace-export"})
    registry.register(manifest())
    assert_code(lambda: registry.authorize("demo-module", {"network-egress"}), "CAPABILITY_NOT_DECLARED")
    assert_code(lambda: registry.authorize("demo-module", ["trace-export"]), "INVALID_CAPABILITY_REQUEST")


def test_registry_authorization_returns_isolated_manifest_copy() -> None:
    registry = ModuleRegistry({"offline-simulation", "trace-export"})
    registry.register(manifest())
    result = registry.authorize("demo-module", {"trace-export"})
    result["capabilities"].clear()
    assert registry.resolve("demo-module")["capabilities"] == ["offline-simulation", "trace-export"]


def test_registry_never_executes_manifest_entrypoint() -> None:
    registry = ModuleRegistry({"offline-simulation", "trace-export"})
    raw = manifest()
    raw["entrypoint"] = "os:system('touch /tmp/should-not-exist')"
    registry.register(raw)
    assert registry.resolve("demo-module")["entrypoint"].startswith("os:")
    assert not Path("/tmp/should-not-exist").exists()


def test_register_path_and_reference_manifest() -> None:
    registry = ModuleRegistry({"offline-simulation", "synthetic-benchmark", "trace-export"})
    result = registry.register_path(ROOT / "manifests/civilian-safety-reference-1.0.json")
    assert result["module_id"] == "civilian-safety-reference"
    assert registry.list_modules() == ("civilian-safety-reference",)


def test_load_manifest_rejects_duplicate_json_keys(tmp_path: Path) -> None:
    path = tmp_path / "duplicate.json"
    path.write_text('{"schema":"civilian-assurance-module-manifest/1.0","schema":"tampered"}', encoding="utf-8")
    assert_code(lambda: load_manifest(path), "DUPLICATE_JSON_KEY")


@pytest.mark.parametrize("content, code", [
    ("not-json", "INVALID_MANIFEST_JSON"),
    ("null", "MANIFEST_NOT_OBJECT"),
    ("NaN", "NONSTANDARD_JSON_NUMBER"),
])
def test_load_manifest_rejects_malformed_documents(tmp_path: Path, content: str, code: str) -> None:
    path = tmp_path / "invalid.json"
    path.write_text(content, encoding="utf-8")
    assert_code(lambda: load_manifest(path), code)


def test_registry_registration_does_not_mutate_caller_data() -> None:
    registry = ModuleRegistry({"offline-simulation", "trace-export"})
    raw = manifest()
    original = deepcopy(raw)
    registry.register(raw)
    assert raw == original


def test_manifest_error_exposes_machine_readable_field() -> None:
    raw = manifest()
    raw["module_id"] = "Bad ID"
    with pytest.raises(ModuleManifestError) as caught:
        validate_manifest(raw)
    assert caught.value.code == "INVALID_FIELD_FORMAT"
    assert caught.value.field == "module_id"


def test_public_schema_and_reference_manifest_are_valid_json() -> None:
    schema = json.loads((ROOT / "schemas/civilian-assurance-module-manifest-1.0.schema.json").read_text())
    reference = load_manifest(ROOT / "manifests/civilian-safety-reference-1.0.json")
    assert schema["properties"]["schema"]["const"] == MANIFEST_SCHEMA
    assert reference["domain"] == "civilian-safety"
