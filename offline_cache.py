"""Content-addressed, offline-only cache for geospatial fixtures."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from typing import Any, Iterable, Mapping

CACHE_SCHEMA = "civilian-safety-cache-manifest/1.0"


class CacheIntegrityError(ValueError):
    """Raised when a local cache artifact or manifest is invalid."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _timestamp(value: Any) -> str:
    if not isinstance(value, str):
        raise CacheIntegrityError("timestamp must be an ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CacheIntegrityError("timestamp must be ISO-8601") from exc
    if parsed.tzinfo is None:
        raise CacheIntegrityError("timestamp must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _nonempty(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CacheIntegrityError(f"{field} must be a non-empty string")
    return value


def validate_manifest(raw: Mapping[str, Any]) -> dict[str, Any]:
    required = {"schema", "cache_id", "created_at", "root", "entries"}
    if not isinstance(raw, Mapping) or set(raw) != required:
        raise CacheIntegrityError("cache manifest keys must exactly match the contract")
    if raw["schema"] != CACHE_SCHEMA:
        raise CacheIntegrityError(f"schema must be {CACHE_SCHEMA}")
    cache_id = _nonempty(raw["cache_id"], "cache_id")
    root = _nonempty(raw["root"], "root")
    created_at = _timestamp(raw["created_at"])
    entries = raw["entries"]
    if not isinstance(entries, list):
        raise CacheIntegrityError("entries must be an array")
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        fields = {"asset_id", "dataset_id", "relative_path", "sha256", "bytes", "media_type", "acquired_at", "license", "source_uri", "evidence_class"}
        if not isinstance(entry, Mapping) or set(entry) != fields:
            raise CacheIntegrityError(f"entry[{index}] keys are invalid")
        asset_id = _nonempty(entry["asset_id"], f"entry[{index}].asset_id")
        if asset_id in seen:
            raise CacheIntegrityError(f"duplicate asset_id: {asset_id}")
        seen.add(asset_id)
        relative_path = _nonempty(entry["relative_path"], f"entry[{index}].relative_path")
        path = Path(relative_path)
        if path.is_absolute() or ".." in path.parts:
            raise CacheIntegrityError(f"entry[{index}].relative_path must stay inside cache root")
        digest = _nonempty(entry["sha256"], f"entry[{index}].sha256")
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise CacheIntegrityError(f"entry[{index}].sha256 must be lowercase SHA-256")
        if not isinstance(entry["bytes"], int) or isinstance(entry["bytes"], bool) or entry["bytes"] < 0:
            raise CacheIntegrityError(f"entry[{index}].bytes must be non-negative")
        if entry["evidence_class"] not in {"external_source", "simulated", "observed"}:
            raise CacheIntegrityError(f"entry[{index}].evidence_class is invalid")
        normalized.append({"asset_id": asset_id, "dataset_id": _nonempty(entry["dataset_id"], f"entry[{index}].dataset_id"), "relative_path": relative_path, "sha256": digest, "bytes": entry["bytes"], "media_type": _nonempty(entry["media_type"], f"entry[{index}].media_type"), "acquired_at": _timestamp(entry["acquired_at"]), "license": _nonempty(entry["license"], f"entry[{index}].license"), "source_uri": _nonempty(entry["source_uri"], f"entry[{index}].source_uri"), "evidence_class": entry["evidence_class"]})
    return {"schema": CACHE_SCHEMA, "cache_id": cache_id, "created_at": created_at, "root": root, "entries": normalized}


def build_entry(*, asset_id: str, dataset_id: str, path: str | Path, cache_root: str | Path, acquired_at: str, license: str, source_uri: str, evidence_class: str = "external_source") -> dict[str, Any]:
    root = Path(cache_root).resolve()
    target = Path(path).resolve()
    try:
        relative = target.relative_to(root).as_posix()
    except ValueError as exc:
        raise CacheIntegrityError("asset path must be inside cache root") from exc
    data_hash = sha256_file(target)
    return {"asset_id": _nonempty(asset_id, "asset_id"), "dataset_id": _nonempty(dataset_id, "dataset_id"), "relative_path": relative, "sha256": data_hash, "bytes": target.stat().st_size, "media_type": "application/octet-stream", "acquired_at": _timestamp(acquired_at), "license": _nonempty(license, "license"), "source_uri": _nonempty(source_uri, "source_uri"), "evidence_class": evidence_class}


def verify_cache(manifest: Mapping[str, Any], cache_root: str | Path, *, max_age_s: float | None = None, now: str | None = None) -> dict[str, Any]:
    normalized = validate_manifest(manifest)
    root = Path(cache_root).resolve()
    current = datetime.now(timezone.utc) if now is None else datetime.fromisoformat(_timestamp(now).replace("Z", "+00:00"))
    errors: list[str] = []
    stale: list[str] = []
    verified: list[str] = []
    for entry in normalized["entries"]:
        path = root / entry["relative_path"]
        if not path.is_file():
            errors.append(f"missing asset: {entry['asset_id']}")
            continue
        if path.stat().st_size != entry["bytes"] or sha256_file(path) != entry["sha256"]:
            errors.append(f"hash or size mismatch: {entry['asset_id']}")
            continue
        age = (current - datetime.fromisoformat(entry["acquired_at"].replace("Z", "+00:00"))).total_seconds()
        if max_age_s is not None and age > max_age_s:
            stale.append(entry["asset_id"])
        else:
            verified.append(entry["asset_id"])
    return {"schema": "civilian-safety-cache-verification/1.0", "cache_id": normalized["cache_id"], "status": "FAIL_CLOSED" if errors else ("REVIEW_STALE" if stale else "PASS"), "errors": errors, "stale": stale, "verified": verified}


def atomic_write_bytes(destination: str | Path, data: bytes) -> None:
    """Write a cache artifact atomically without network or partial-file state."""
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=f".{target.name}.", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
        stream.flush()
    temporary.replace(target)


def content_addressed_path(cache_root: str | Path, data: bytes, suffix: str = ".bin") -> Path:
    digest = sha256_bytes(data)
    return Path(cache_root) / "objects" / digest[:2] / f"{digest}{suffix}"
