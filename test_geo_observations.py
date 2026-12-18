from __future__ import annotations

import json
from pathlib import Path

import pytest

from geo_observations import (
    FixtureObservationAdapter,
    GeoObservationError,
    StacMetadataAdapter,
    quality_gate,
    validate_observation,
)

ROOT = Path(__file__).resolve().parent
FIXTURES = json.loads((ROOT / "examples/geo_observations.json").read_text(encoding="utf-8"))


def test_all_offline_geo_fixtures_validate_and_have_explicit_evidence():
    assert len(FIXTURES) == 5
    for fixture in FIXTURES:
        normalized = validate_observation(fixture)
        assert normalized["evidence_class"] == "simulated"
        assert normalized["schema"] == "civilian-safety-observation/1.0"


def test_quality_gate_passes_good_fixture_and_reviews_stale_conflicting_fixture():
    good = quality_gate(FIXTURES[0])
    stale = quality_gate(FIXTURES[-1])
    assert good["status"] == "PASS_WITHIN_MODEL"
    assert good["human_review_required"] is False
    assert stale["status"] == "REVIEW"
    assert stale["human_review_required"] is True
    assert {"OBSERVATION_TOO_STALE", "LOW_CONFIDENCE", "OBSERVATION_INCOMPLETE"} <= set(stale["reasons"])


def test_fixture_adapter_is_offline_and_normalizes_datetime(tmp_path):
    path = tmp_path / "observation.json"
    path.write_text(json.dumps(FIXTURES[0]), encoding="utf-8")
    adapter = FixtureObservationAdapter()
    assert adapter.load(path)["observation_id"] == "flood-001"


def test_rejects_open_polygon_ring_and_invalid_coordinate():
    invalid = dict(FIXTURES[0])
    invalid["geometry"] = {"type": "Polygon", "coordinates": [[[181, 50], [8, 50], [8, 51], [181, 50]]]}
    with pytest.raises(GeoObservationError) as error:
        validate_observation(invalid)
    assert error.value.code in {"COORDINATE_OUT_OF_RANGE", "UNCLOSED_RING"}


def test_rejects_future_observation_and_unknown_quality_field():
    future = dict(FIXTURES[0])
    future["observed_at"] = "2026-01-02T00:00:00Z"
    future["evaluation_time"] = "2026-01-01T00:00:00Z"
    with pytest.raises(GeoObservationError, match="after evaluation_time"):
        validate_observation(future)
    unknown = json.loads(json.dumps(FIXTURES[0]))
    unknown["quality"]["sensor_bias"] = 0.1
    with pytest.raises(GeoObservationError):
        validate_observation(unknown)


def test_stac_adapter_is_metadata_only_and_preserves_external_evidence():
    item = json.loads((ROOT / "examples/stac_item_fixture.json").read_text(encoding="utf-8"))
    observation = StacMetadataAdapter().from_item(item)
    assert observation["source"]["kind"] == "stac-item"
    assert observation["evidence_class"] == "external_source"
    assert observation["provenance"]["parent_uri"] == "fixture-sentinel-scene-001"
    assert quality_gate(observation)["status"] == "PASS_WITHIN_MODEL"


def test_stac_adapter_rejects_missing_datetime():
    with pytest.raises(GeoObservationError, match="datetime"):
        StacMetadataAdapter().from_item({"type": "Feature", "id": "x", "geometry": FIXTURES[1]["geometry"], "properties": {}})
