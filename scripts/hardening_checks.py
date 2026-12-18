#!/usr/bin/env python3
"""Deterministic hardening probes for broad-phase resource behavior."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from realtime_reachability import broad_phase_grid


def collocated_inputs(objects: int, time_layers: int = 2) -> tuple[np.ndarray, np.ndarray]:
    if isinstance(objects, bool) or not isinstance(objects, int) or objects < 1:
        raise ValueError("objects must be a positive integer")
    if isinstance(time_layers, bool) or not isinstance(time_layers, int) or time_layers < 1:
        raise ValueError("time_layers must be a positive integer")
    centers = np.zeros((objects, time_layers, 2), dtype=np.float64)
    radii = np.ones((objects, time_layers), dtype=np.float64)
    return centers, radii


def candidate_ratio(candidate_count: int, objects: int, time_layers: int) -> float:
    denominator = max(1, time_layers * objects * (objects - 1) // 2)
    return float(candidate_count) / denominator


def evaluate_candidate_metrics(
    *,
    candidate_count: int,
    objects: int,
    time_layers: int,
    bucket_peak: int,
    warn_ratio: float = 0.25,
    fail_ratio: float = 0.75,
    max_bucket_size: int = 10_000,
) -> dict[str, Any]:
    ratio = candidate_ratio(candidate_count, objects, time_layers)
    if not 0 <= warn_ratio <= fail_ratio <= 1:
        raise ValueError("ratio thresholds must satisfy 0 <= warn <= fail <= 1")
    if bucket_peak < 0 or max_bucket_size < 1:
        raise ValueError("bucket values are invalid")
    reasons: list[str] = []
    status = "PASS"
    if ratio >= fail_ratio:
        status = "FAIL"
        reasons.append("CANDIDATE_RATIO_EXCEEDED")
    elif ratio >= warn_ratio:
        status = "WARN"
        reasons.append("CANDIDATE_RATIO_HIGH")
    if bucket_peak > max_bucket_size:
        status = "FAIL"
        reasons.append("BUCKET_EXPLOSION")
    return {
        "schema": "civilian-safety-hardening/1.0",
        "status": status,
        "objects": objects,
        "time_layers": time_layers,
        "candidate_count": candidate_count,
        "candidate_ratio": ratio,
        "bucket_peak": bucket_peak,
        "thresholds": {
            "warn_ratio": warn_ratio,
            "fail_ratio": fail_ratio,
            "max_bucket_size": max_bucket_size,
        },
        "reasons": reasons,
    }


def run_collocated_probe(objects: int = 32, time_layers: int = 2) -> dict[str, Any]:
    centers, radii = collocated_inputs(objects, time_layers)
    candidates = broad_phase_grid(centers, radii)
    # Collocated disks occupy one grid cell; this is the deterministic peak.
    bucket_peak = objects
    result = evaluate_candidate_metrics(
        candidate_count=len(candidates),
        objects=objects,
        time_layers=time_layers,
        bucket_peak=bucket_peak,
    )
    result["probe"] = "collocated_agents"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects", type=int, default=32)
    parser.add_argument("--time-layers", type=int, default=2)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_collocated_probe(args.objects, args.time_layers)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "candidate_ratio": result["candidate_ratio"]}, sort_keys=True))
    return 0 if result["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
