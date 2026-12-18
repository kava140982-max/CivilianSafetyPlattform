#!/usr/bin/env python3
"""Create and independently validate hash-bound offline evidence bundles."""
from __future__ import annotations
from pathlib import Path
import hashlib, json, re
from typing import Any, Mapping
from verification_engine import validate_result

SCHEMA = "evidence-bundle/1.0"
_RUN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._:-]{7,127}$")
class EvidenceBundleError(ValueError):
    def __init__(self, code: str, message: str, field: str | None = None):
        self.code, self.field = code, field
        super().__init__(message)

def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""): digest.update(block)
    return digest.hexdigest()

def create_bundle(root: str | Path, run_id: str, verification_results: list[Mapping[str, Any]], *, created_at: str, roles: Mapping[str, str] | None = None) -> dict[str, Any]:
    root = Path(root).resolve()
    if not isinstance(run_id, str) or _RUN.fullmatch(run_id) is None: raise EvidenceBundleError("INVALID_RUN_ID", "invalid run_id")
    if not verification_results: raise EvidenceBundleError("NO_VERIFICATION_RESULTS", "bundle needs verification results")
    normalized_results = [validate_result(item) for item in verification_results]
    artifacts = []
    for path in sorted(p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts):
        relative = path.relative_to(root).as_posix()
        if relative.startswith("evidence-"): continue
        artifacts.append({"path": relative, "role": (roles or {}).get(relative, "supporting-artifact"), "sha256": _sha(path), "size": path.stat().st_size})
    return {"schema": SCHEMA, "run_id": run_id, "created_at": created_at, "artifacts": artifacts, "verification_results": normalized_results}

def validate_bundle(bundle: Mapping[str, Any], root: str | Path | None = None) -> dict[str, Any]:
    if not isinstance(bundle, Mapping) or set(bundle) != {"schema", "run_id", "created_at", "artifacts", "verification_results"}:
        raise EvidenceBundleError("BUNDLE_KEYS_INVALID", "bundle keys must be exact")
    if bundle["schema"] != SCHEMA or not isinstance(bundle["run_id"], str) or _RUN.fullmatch(bundle["run_id"]) is None:
        raise EvidenceBundleError("INVALID_BUNDLE_IDENTITY", "invalid schema or run_id")
    if not isinstance(bundle["created_at"], str) or not bundle["created_at"]: raise EvidenceBundleError("INVALID_CREATED_AT", "created_at must be non-empty")
    if not isinstance(bundle["artifacts"], list) or not bundle["artifacts"]: raise EvidenceBundleError("NO_ARTIFACTS", "bundle must contain artifacts")
    seen = set(); normalized_artifacts = []
    base = Path(root).resolve() if root is not None else None
    for index, item in enumerate(bundle["artifacts"]):
        if not isinstance(item, Mapping) or set(item) != {"path", "role", "sha256", "size"}: raise EvidenceBundleError("INVALID_ARTIFACT", f"invalid artifact at index {index}")
        relative = item["path"]
        if not isinstance(relative, str) or not relative or relative.startswith("/") or ".." in Path(relative).parts or relative in seen: raise EvidenceBundleError("INVALID_ARTIFACT_PATH", "artifact paths must be unique and confined")
        if not isinstance(item["role"], str) or not re.fullmatch(r"[0-9a-f]{64}", str(item["sha256"])) or not isinstance(item["size"], int) or item["size"] < 0: raise EvidenceBundleError("INVALID_ARTIFACT_METADATA", "invalid artifact metadata")
        seen.add(relative); normalized_artifacts.append(dict(item))
        if base is not None:
            path = base / relative
            if not path.is_file() or path.stat().st_size != item["size"] or _sha(path) != item["sha256"]: raise EvidenceBundleError("ARTIFACT_INTEGRITY_FAILED", f"artifact hash mismatch: {relative}")
    results = [validate_result(item) for item in bundle["verification_results"]]
    return {"schema": SCHEMA, "run_id": bundle["run_id"], "created_at": bundle["created_at"], "artifacts": normalized_artifacts, "verification_results": results}

def write_bundle(bundle: Mapping[str, Any], path: str | Path) -> None:
    normalized = validate_bundle(bundle)
    Path(path).write_text(json.dumps(normalized, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
