"""M5Stack GO local telemetry bridge.

The bridge defines a newline-delimited JSON protocol suitable for an M5Stack
Arduino/UiFlow sketch over USB serial. It has no serial or network dependency;
production transport is deliberately outside this module.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Iterable, Mapping

from geo_observations import OBSERVATION_SCHEMA, validate_observation

TELEMETRY_SCHEMA = "civilian-safety-m5stack-telemetry/1.0"
_TRANSPORTS = {"usb-serial", "replay"}


class M5StackTelemetryError(ValueError):
    """Fail-closed telemetry frame error."""


def _finite(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise M5StackTelemetryError(f"{field} must be finite")
    return float(value)


def _timestamp(value: Any) -> str:
    if not isinstance(value, str):
        raise M5StackTelemetryError("captured_at must be an ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise M5StackTelemetryError("captured_at must be ISO-8601") from exc
    if parsed.tzinfo is None:
        raise M5StackTelemetryError("captured_at must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_frame(raw: Mapping[str, Any]) -> dict[str, Any]:
    required = {"schema", "device_id", "sequence", "captured_at", "location", "sensors", "battery_pct", "transport"}
    if not isinstance(raw, Mapping) or set(raw) != required:
        raise M5StackTelemetryError("telemetry frame keys must exactly match the protocol")
    if raw["schema"] != TELEMETRY_SCHEMA:
        raise M5StackTelemetryError(f"schema must be {TELEMETRY_SCHEMA}")
    if not isinstance(raw["device_id"], str) or not raw["device_id"]:
        raise M5StackTelemetryError("device_id must be non-empty")
    if not isinstance(raw["sequence"], int) or isinstance(raw["sequence"], bool) or raw["sequence"] < 0:
        raise M5StackTelemetryError("sequence must be a non-negative integer")
    captured_at = _timestamp(raw["captured_at"])
    location = raw["location"]
    if location is not None:
        if not isinstance(location, Mapping) or set(location) != {"lat", "lon"}:
            raise M5StackTelemetryError("location must be null or contain exactly lat and lon")
        lat, lon = _finite(location["lat"], "location.lat"), _finite(location["lon"], "location.lon")
        if not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise M5StackTelemetryError("location is outside WGS84 bounds")
        location = {"lat": lat, "lon": lon}
    sensors = raw["sensors"]
    if not isinstance(sensors, Mapping) or not sensors:
        raise M5StackTelemetryError("sensors must be a non-empty object")
    normalized_sensors = {}
    for name, value in sensors.items():
        if not isinstance(name, str) or not name:
            raise M5StackTelemetryError("sensor names must be non-empty strings")
        normalized_sensors[name] = _finite(value, f"sensors.{name}")
    battery = _finite(raw["battery_pct"], "battery_pct")
    if not 0 <= battery <= 100:
        raise M5StackTelemetryError("battery_pct must be within [0,100]")
    if raw["transport"] not in _TRANSPORTS:
        raise M5StackTelemetryError("transport must be usb-serial or replay")
    return {"schema": TELEMETRY_SCHEMA, "device_id": raw["device_id"], "sequence": raw["sequence"], "captured_at": captured_at, "location": location, "sensors": normalized_sensors, "battery_pct": battery, "transport": raw["transport"]}


def encode_frame(frame: Mapping[str, Any]) -> str:
    """Return one canonical NDJSON line for USB serial or a replay file."""
    return json.dumps(normalize_frame(frame), sort_keys=True, separators=(",", ":")) + "\n"


def decode_lines(lines: Iterable[str]) -> list[dict[str, Any]]:
    frames: list[dict[str, Any]] = []
    previous_sequence: int | None = None
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
            frame = normalize_frame(raw)
        except (json.JSONDecodeError, M5StackTelemetryError) as exc:
            raise M5StackTelemetryError(f"invalid telemetry line {line_number}: {exc}") from exc
        if previous_sequence is not None and frame["sequence"] <= previous_sequence:
            raise M5StackTelemetryError("telemetry sequence must increase strictly")
        previous_sequence = frame["sequence"]
        frames.append(frame)
    return frames


def replay(path: str | Path) -> list[dict[str, Any]]:
    return decode_lines(Path(path).read_text(encoding="utf-8").splitlines())


def frame_to_observation(frame: Mapping[str, Any], *, sensor: str, unit: str, scenario_id: str = "m5stack-local-telemetry") -> dict[str, Any]:
    normalized = normalize_frame(frame)
    if normalized["location"] is None:
        raise M5StackTelemetryError("a location is required to create a Geo-Observation")
    if sensor not in normalized["sensors"]:
        raise M5StackTelemetryError(f"sensor is absent: {sensor}")
    timestamp = normalized["captured_at"]
    point = {"type": "Point", "coordinates": [normalized["location"]["lon"], normalized["location"]["lat"]]}
    observation = {"schema": OBSERVATION_SCHEMA, "observation_id": f"m5:{normalized['device_id']}:{normalized['sequence']}", "scenario_id": scenario_id, "observed_at": timestamp, "evaluation_time": timestamp, "geometry": point, "source": {"kind": "m5stack-go", "dataset_id": normalized["device_id"], "license": "device-owner-controlled", "uri": f"m5stack://{normalized['device_id']}/{normalized['sequence']}"}, "measurement": {"type": sensor, "value": normalized["sensors"][sensor], "unit": unit, "confidence": 0.5}, "quality": {"spatial_resolution_m": 100.0, "freshness_s": 0.0, "missing_area_ratio": 0.0, "cloud_cover_ratio": 0.0, "source_reliability": 0.5}, "provenance": {"content_sha256": "0" * 64, "retrieved_at": timestamp, "parent_uri": f"m5stack://{normalized['device_id']}"}, "evidence_class": "observed"}
    return validate_observation(observation)
