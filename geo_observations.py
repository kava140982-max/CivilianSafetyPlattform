"""Offline geospatial observation contracts and adapter SDK.

This module validates observation metadata and GeoJSON-like geometries without
network access. It never downloads imagery, issues alerts, or authorizes an
operational decision.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Protocol

OBSERVATION_SCHEMA = "civilian-safety-observation/1.0"
EVIDENCE_CLASSES = {"implemented", "observed", "simulated", "external_source"}
_GEOMETRY_TYPES = {"Point", "Polygon", "MultiPolygon"}


class GeoObservationError(ValueError):
    """Fail-closed validation error with a machine-readable code and field."""

    def __init__(self, code: str, message: str, *, field: str | None = None) -> None:
        self.code = code
        self.field = field
        super().__init__(message)


def _error(code: str, message: str, field: str | None = None) -> GeoObservationError:
    return GeoObservationError(code, message, field=field)


def _finite(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise _error("NONFINITE_VALUE", f"{field} must be finite", field)
    return float(value)


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _error("INVALID_STRING", f"{field} must be a non-empty string", field)
    return value


def _iso_datetime(value: Any, field: str) -> datetime:
    text = _string(value, field)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise _error("INVALID_DATETIME", f"{field} must be ISO-8601", field) from exc
    if parsed.tzinfo is None:
        raise _error("NAIVE_DATETIME", f"{field} must include a timezone", field)
    return parsed.astimezone(timezone.utc)


def _coordinate(value: Any, field: str) -> list[float]:
    if not isinstance(value, list) or len(value) < 2:
        raise _error("INVALID_COORDINATE", f"{field} must contain longitude and latitude", field)
    result = [_finite(value[0], f"{field}[0]"), _finite(value[1], f"{field}[1]")]
    if not -180 <= result[0] <= 180 or not -90 <= result[1] <= 90:
        raise _error("COORDINATE_OUT_OF_RANGE", f"{field} is outside WGS84 bounds", field)
    return result


def _geometry(geometry: Any, field: str = "geometry") -> dict[str, Any]:
    if not isinstance(geometry, Mapping) or set(geometry) != {"type", "coordinates"}:
        raise _error("INVALID_GEOMETRY", f"{field} must contain exactly type and coordinates", field)
    geometry_type = geometry.get("type")
    if geometry_type not in _GEOMETRY_TYPES:
        raise _error("UNSUPPORTED_GEOMETRY", f"{field}.type is unsupported", field)

    def ring(value: Any, ring_field: str) -> list[list[float]]:
        if not isinstance(value, list) or len(value) < 4:
            raise _error("INVALID_RING", f"{ring_field} must contain at least four coordinates", ring_field)
        coords = [_coordinate(item, f"{ring_field}[{index}]") for index, item in enumerate(value)]
        if coords[0] != coords[-1]:
            raise _error("UNCLOSED_RING", f"{ring_field} must be closed", ring_field)
        return coords

    coordinates = geometry["coordinates"]
    if geometry_type == "Point":
        normalized: Any = _coordinate(coordinates, f"{field}.coordinates")
    elif geometry_type == "Polygon":
        if not isinstance(coordinates, list) or not coordinates:
            raise _error("INVALID_POLYGON", f"{field}.coordinates must contain rings", field)
        normalized = [ring(item, f"{field}.coordinates[{index}]") for index, item in enumerate(coordinates)]
    else:
        if not isinstance(coordinates, list) or not coordinates:
            raise _error("INVALID_MULTIPOLYGON", f"{field}.coordinates must contain polygons", field)
        normalized = []
        for polygon_index, polygon in enumerate(coordinates):
            if not isinstance(polygon, list) or not polygon:
                raise _error("INVALID_MULTIPOLYGON", f"{field}.coordinates[{polygon_index}] is invalid", field)
            normalized.append([ring(item, f"{field}.coordinates[{polygon_index}][{ring_index}]") for ring_index, item in enumerate(polygon)])
    return {"type": geometry_type, "coordinates": normalized}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _error("DUPLICATE_JSON_KEY", f"duplicate JSON key: {key}", key)
        result[key] = value
    return result


def load_observation(path: str | Path) -> dict[str, Any]:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_object, parse_constant=lambda value: (_ for _ in ()).throw(_error("NONSTANDARD_JSON_NUMBER", f"non-standard JSON number: {value}")))
    except GeoObservationError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise _error("INVALID_JSON", "observation is not valid UTF-8 JSON") from exc
    return validate_observation(raw)


def validate_observation(raw: Mapping[str, Any]) -> dict[str, Any]:
    required = {"schema", "observation_id", "scenario_id", "observed_at", "evaluation_time", "geometry", "source", "measurement", "quality", "provenance", "evidence_class"}
    if not isinstance(raw, Mapping) or set(raw) != required:
        raise _error("OBSERVATION_KEYS_INVALID", "observation keys must exactly match the versioned contract")
    if raw["schema"] != OBSERVATION_SCHEMA:
        raise _error("UNSUPPORTED_SCHEMA", f"schema must be {OBSERVATION_SCHEMA}", "schema")
    observation_id = _string(raw["observation_id"], "observation_id")
    scenario_id = _string(raw["scenario_id"], "scenario_id")
    observed_at = _iso_datetime(raw["observed_at"], "observed_at")
    evaluation_time = _iso_datetime(raw["evaluation_time"], "evaluation_time")
    if observed_at > evaluation_time:
        raise _error("FUTURE_OBSERVATION", "observed_at cannot be after evaluation_time", "observed_at")
    geometry = _geometry(raw["geometry"])

    source = raw["source"]
    if not isinstance(source, Mapping) or set(source) != {"kind", "dataset_id", "license", "uri"}:
        raise _error("SOURCE_KEYS_INVALID", "source keys are incomplete or unknown", "source")
    source_normalized = {key: _string(source[key], f"source.{key}") for key in source}

    measurement = raw["measurement"]
    if not isinstance(measurement, Mapping) or set(measurement) != {"type", "value", "unit", "confidence"}:
        raise _error("MEASUREMENT_KEYS_INVALID", "measurement keys are incomplete or unknown", "measurement")
    confidence = _finite(measurement["confidence"], "measurement.confidence")
    if not 0 <= confidence <= 1:
        raise _error("CONFIDENCE_OUT_OF_RANGE", "measurement.confidence must be within [0,1]", "measurement.confidence")
    measurement_normalized = {"type": _string(measurement["type"], "measurement.type"), "value": _finite(measurement["value"], "measurement.value"), "unit": _string(measurement["unit"], "measurement.unit"), "confidence": confidence}

    quality = raw["quality"]
    quality_keys = {"spatial_resolution_m", "freshness_s", "missing_area_ratio", "cloud_cover_ratio", "source_reliability"}
    if not isinstance(quality, Mapping) or set(quality) != quality_keys:
        raise _error("QUALITY_KEYS_INVALID", "quality keys are incomplete or unknown", "quality")
    quality_normalized = {key: _finite(quality[key], f"quality.{key}") for key in quality_keys}
    if quality_normalized["spatial_resolution_m"] <= 0 or quality_normalized["freshness_s"] < 0:
        raise _error("QUALITY_RANGE_INVALID", "spatial resolution must be positive and freshness non-negative", "quality")
    for key in ("missing_area_ratio", "cloud_cover_ratio", "source_reliability"):
        if not 0 <= quality_normalized[key] <= 1:
            raise _error("QUALITY_RANGE_INVALID", f"quality.{key} must be within [0,1]", f"quality.{key}")

    provenance = raw["provenance"]
    if not isinstance(provenance, Mapping) or set(provenance) != {"content_sha256", "retrieved_at", "parent_uri"}:
        raise _error("PROVENANCE_KEYS_INVALID", "provenance keys are incomplete or unknown", "provenance")
    digest = _string(provenance["content_sha256"], "provenance.content_sha256")
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise _error("INVALID_SHA256", "provenance.content_sha256 must be lowercase SHA-256", "provenance.content_sha256")
    provenance_normalized = {"content_sha256": digest, "retrieved_at": _iso_datetime(provenance["retrieved_at"], "provenance.retrieved_at").isoformat().replace("+00:00", "Z"), "parent_uri": _string(provenance["parent_uri"], "provenance.parent_uri")}
    evidence_class = raw["evidence_class"]
    if evidence_class not in EVIDENCE_CLASSES:
        raise _error("INVALID_EVIDENCE_CLASS", "evidence_class is not supported", "evidence_class")
    return {"schema": OBSERVATION_SCHEMA, "observation_id": observation_id, "scenario_id": scenario_id, "observed_at": observed_at.isoformat().replace("+00:00", "Z"), "evaluation_time": evaluation_time.isoformat().replace("+00:00", "Z"), "geometry": geometry, "source": source_normalized, "measurement": measurement_normalized, "quality": quality_normalized, "provenance": provenance_normalized, "evidence_class": evidence_class}


def quality_gate(observation: Mapping[str, Any], *, max_freshness_s: float = 86400.0, min_confidence: float = 0.6, min_source_reliability: float = 0.5, max_missing_area_ratio: float = 0.5, max_cloud_cover_ratio: float = 0.8) -> dict[str, Any]:
    normalized = validate_observation(observation)
    reasons: list[str] = []
    quality = normalized["quality"]
    confidence = normalized["measurement"]["confidence"]
    if quality["freshness_s"] > max_freshness_s:
        reasons.append("OBSERVATION_TOO_STALE")
    if confidence < min_confidence:
        reasons.append("LOW_CONFIDENCE")
    if quality["source_reliability"] < min_source_reliability:
        reasons.append("LOW_SOURCE_RELIABILITY")
    if quality["missing_area_ratio"] > max_missing_area_ratio:
        reasons.append("OBSERVATION_INCOMPLETE")
    if quality["cloud_cover_ratio"] > max_cloud_cover_ratio:
        reasons.append("CLOUD_COVER_TOO_HIGH")
    return {"schema": "civilian-safety-observation-quality/1.0", "observation_id": normalized["observation_id"], "status": "PASS_WITHIN_MODEL" if not reasons else "REVIEW", "human_review_required": bool(reasons), "reasons": reasons, "evidence_class": normalized["evidence_class"]}


class ObservationAdapter(Protocol):
    def load(self, source: str | Path) -> dict[str, Any]: ...


class FixtureObservationAdapter:
    """Loads an already-downloaded fixture; it never performs network access."""

    def load(self, source: str | Path) -> dict[str, Any]:
        return load_observation(source)


class StacMetadataAdapter:
    """Converts a local STAC Item's metadata into the observation contract."""

    def load(self, source: str | Path) -> dict[str, Any]:
        raw = json.loads(Path(source).read_text(encoding="utf-8"))
        return self.from_item(raw)

    def from_item(self, item: Mapping[str, Any], *, scenario_id: str = "stac-metadata", measurement_type: str = "scene_presence", value: float = 1.0, unit: str = "boolean") -> dict[str, Any]:
        if not isinstance(item, Mapping) or item.get("type") != "Feature" or not item.get("id"):
            raise _error("INVALID_STAC_ITEM", "STAC adapter accepts a local Feature item with an id")
        properties = item.get("properties")
        if not isinstance(properties, Mapping) or not properties.get("datetime"):
            raise _error("STAC_DATETIME_MISSING", "STAC item properties.datetime is required")
        uri = str(item.get("self", item.get("id")))
        license_name = str(item.get("license", "NOASSERTION"))
        canonical = json.dumps(item, sort_keys=True, separators=(",", ":")).encode("utf-8")
        observed = _iso_datetime(properties["datetime"], "properties.datetime")
        now = observed
        return validate_observation({"schema": OBSERVATION_SCHEMA, "observation_id": f"stac:{item['id']}", "scenario_id": scenario_id, "observed_at": observed.isoformat().replace("+00:00", "Z"), "evaluation_time": now.isoformat().replace("+00:00", "Z"), "geometry": item.get("geometry"), "source": {"kind": "stac-item", "dataset_id": str(item.get("collection", item["id"])), "license": license_name, "uri": uri}, "measurement": {"type": measurement_type, "value": value, "unit": unit, "confidence": 1.0}, "quality": {"spatial_resolution_m": 1.0, "freshness_s": 0.0, "missing_area_ratio": 0.0, "cloud_cover_ratio": float(properties.get("eo:cloud_cover", 0.0)) / 100.0, "source_reliability": 0.5}, "provenance": {"content_sha256": hashlib.sha256(canonical).hexdigest(), "retrieved_at": now.isoformat().replace("+00:00", "Z"), "parent_uri": uri}, "evidence_class": "external_source"})


def write_quality_report(observation: Mapping[str, Any], path: str | Path) -> None:
    Path(path).write_text(json.dumps(quality_gate(observation), indent=2, sort_keys=True) + "\n", encoding="utf-8")
