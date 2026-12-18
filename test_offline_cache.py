from __future__ import annotations

import json
from pathlib import Path

import pytest

from offline_cache import (
    CACHE_SCHEMA,
    CacheIntegrityError,
    atomic_write_bytes,
    build_entry,
    content_addressed_path,
    validate_manifest,
    verify_cache,
)

ROOT = Path(__file__).resolve().parent


def _manifest(tmp_path: Path, *, acquired_at: str = "2026-01-01T00:00:00Z"):
    asset = tmp_path / "objects" / "fixture.json"
    asset.parent.mkdir(parents=True)
    asset.write_bytes(b"fixture-v1")
    return {"schema": CACHE_SCHEMA, "cache_id": "test-cache", "created_at": "2026-01-01T00:00:00Z", "root": "test", "entries": [build_entry(asset_id="fixture", dataset_id="test-dataset", path=asset, cache_root=tmp_path, acquired_at=acquired_at, license="CC0-1.0", source_uri="fixture://test", evidence_class="simulated")]}


def test_content_addressed_path_and_atomic_write_are_deterministic(tmp_path):
    data = b"same bytes"
    destination = content_addressed_path(tmp_path, data, suffix=".json")
    atomic_write_bytes(destination, data)
    assert destination.is_file()
    assert destination.read_bytes() == data
    assert content_addressed_path(tmp_path, data, suffix=".json") == destination


def test_verify_cache_passes_valid_fixture(tmp_path):
    manifest = _manifest(tmp_path)
    result = verify_cache(manifest, tmp_path, now="2026-01-01T00:01:00Z", max_age_s=3600)
    assert result["status"] == "PASS"
    assert result["verified"] == ["fixture"]


def test_verify_cache_returns_review_for_stale_but_intact_fixture(tmp_path):
    manifest = _manifest(tmp_path)
    result = verify_cache(manifest, tmp_path, now="2026-01-02T00:00:00Z", max_age_s=3600)
    assert result["status"] == "REVIEW_STALE"
    assert result["stale"] == ["fixture"]


def test_verify_cache_fails_closed_on_tampered_bytes(tmp_path):
    manifest = _manifest(tmp_path)
    (tmp_path / "objects" / "fixture.json").write_bytes(b"tampered")
    result = verify_cache(manifest, tmp_path)
    assert result["status"] == "FAIL_CLOSED"
    assert "hash or size mismatch: fixture" in result["errors"]


def test_manifest_rejects_path_escape_and_duplicate_asset(tmp_path):
    manifest = _manifest(tmp_path)
    escaped = json.loads(json.dumps(manifest))
    escaped["entries"][0]["relative_path"] = "../outside"
    with pytest.raises(CacheIntegrityError):
        validate_manifest(escaped)
    duplicate = json.loads(json.dumps(manifest))
    duplicate["entries"].append(dict(duplicate["entries"][0]))
    with pytest.raises(CacheIntegrityError, match="duplicate asset_id"):
        validate_manifest(duplicate)
