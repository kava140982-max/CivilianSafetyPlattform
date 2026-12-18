#!/usr/bin/env python3
"""Validate offline civilian-safety geospatial observation fixtures."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from geo_observations import FixtureObservationAdapter, quality_gate  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation", type=Path)
    parser.add_argument("--quality-output", type=Path)
    args = parser.parse_args(argv)
    try:
        observation = FixtureObservationAdapter().load(args.observation)
        quality = quality_gate(observation)
    except ValueError as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    if args.quality_output:
        args.quality_output.parent.mkdir(parents=True, exist_ok=True)
        args.quality_output.write_text(json.dumps(quality, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"observation_id": observation["observation_id"], "status": quality["status"], "reasons": quality["reasons"]}, sort_keys=True))
    return 0 if quality["status"] == "PASS_WITHIN_MODEL" else 2


if __name__ == "__main__":
    raise SystemExit(main())
