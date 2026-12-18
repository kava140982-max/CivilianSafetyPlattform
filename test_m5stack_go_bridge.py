from __future__ import annotations

import json
from pathlib import Path

import pytest

from hardware.m5stack_go_bridge import (
    M5StackTelemetryError,
    decode_lines,
    frame_to_observation,
    normalize_frame,
    replay,
)

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "examples/m5stack_go_telemetry.ndjson"


def test_m5stack_fixture_replays_with_strictly_increasing_sequence():
    frames = replay(FIXTURE)
    assert [frame["sequence"] for frame in frames] == [0, 1]
    assert frames[0]["transport"] == "replay"


def test_m5stack_frame_becomes_observed_geo_observation():
    frame = replay(FIXTURE)[0]
    observation = frame_to_observation(frame, sensor="temperature_c", unit="degC")
    assert observation["evidence_class"] == "observed"
    assert observation["source"]["kind"] == "m5stack-go"
    assert observation["measurement"]["value"] == 21.4


@pytest.mark.parametrize("bad_field", ["battery_pct", "sequence", "captured_at"])
def test_m5stack_rejects_malformed_frames(bad_field):
    frame = replay(FIXTURE)[0]
    frame[bad_field] = -1 if bad_field != "captured_at" else "not-a-date"
    with pytest.raises(M5StackTelemetryError):
        normalize_frame(frame)


def test_m5stack_rejects_non_monotone_sequence():
    lines = FIXTURE.read_text(encoding="utf-8").splitlines()
    second = json.loads(lines[1])
    second["sequence"] = 0
    with pytest.raises(M5StackTelemetryError, match="increase strictly"):
        decode_lines([lines[0], json.dumps(second)])


def test_m5stack_requires_location_for_geo_conversion():
    frame = replay(FIXTURE)[0]
    frame["location"] = None
    with pytest.raises(M5StackTelemetryError, match="location"):
        frame_to_observation(frame, sensor="temperature_c", unit="degC")
