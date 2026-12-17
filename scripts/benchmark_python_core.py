#!/usr/bin/env python3
"""Measure deterministic synthetic batch-reachability scaling; not real-time certification."""
from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path
import statistics
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from realtime_reachability import batch_reachability, broad_phase_pairs  # noqa: E402


def measure(size: int, frames: int, repeats: int, seed: int) -> dict:
    rng = np.random.default_rng(seed + size)
    positions = rng.uniform(-10_000, 10_000, size=(size, 2))
    velocities = rng.uniform(-15, 15, size=(size, 2))
    covariances = np.tile(np.diag([4.0, 9.0]), (size, 1, 1))
    acceleration = np.full(size, 3.0)
    times = np.linspace(0.0, 2.0, frames)
    elapsed = []
    pair_counts = []
    for _ in range(repeats):
        start = time.perf_counter()
        centers, radii = batch_reachability(
            positions, velocities, covariances, times, acceleration
        )
        pairs = broad_phase_pairs(centers, radii)
        elapsed.append(time.perf_counter() - start)
        pair_counts.append(int(len(pairs)))
    return {
        "objects": size,
        "frames": frames,
        "repeats": repeats,
        "median_seconds": statistics.median(elapsed),
        "min_seconds": min(elapsed),
        "max_seconds": max(elapsed),
        "pair_count_per_run": pair_counts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", default="50,100,250,500")
    parser.add_argument("--frames", type=int, default=16)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20261217)
    parser.add_argument("--output", type=Path, default=ROOT / "python_core_benchmark.json")
    args = parser.parse_args()
    sizes = [int(value) for value in args.sizes.split(",")]
    if not sizes or any(size <= 0 for size in sizes) or args.frames <= 0 or args.repeats <= 0:
        parser.error("sizes, frames and repeats must be positive")
    result = {
        "benchmark_scope": "synthetic NumPy batch reachability plus exact broad phase",
        "not_a_claim": "not real-time certification, safety validation, or representative production load",
        "python": platform.python_version(),
        "numpy": np.__version__,
        "seed": args.seed,
        "results": [measure(size, args.frames, args.repeats, args.seed) for size in sizes],
    }
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
