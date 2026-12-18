#!/usr/bin/env python3
"""Deterministic broad-phase scaling benchmark.

The benchmark compares the spatial grid with an independent exact oracle over
sparse, dense, boundary, and collocated synthetic profiles. It reports p50,
p95, and p99 timings. A baseline file can optionally be supplied; baseline
comparison is informational by default and is never a real-time certification.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from realtime_reachability import broad_phase_grid, broad_phase_pairs  # noqa: E402


def percentile(values: list[float], fraction: float) -> float:
    return float(np.percentile(np.asarray(values, dtype=float), fraction * 100.0, method="linear"))


def make_cloud(objects: int, frames: int, seed: int, profile: str) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    if profile == "sparse":
        centers = rng.uniform(-100_000.0, 100_000.0, size=(objects, frames, 2))
        radii = rng.uniform(0.5, 2.0, size=(objects, frames))
    elif profile == "dense":
        centers = rng.normal(0.0, 25.0, size=(objects, frames, 2))
        radii = rng.uniform(1.0, 8.0, size=(objects, frames))
    elif profile == "cell-boundary":
        offsets = rng.uniform(-1e-10, 1e-10, size=(objects, frames, 2))
        centers = np.floor(rng.uniform(-50.0, 50.0, size=(objects, frames, 2))) + offsets
        radii = rng.uniform(0.0, 2.0, size=(objects, frames))
    elif profile == "collocated":
        centers = rng.normal(0.0, 1e-9, size=(objects, frames, 2))
        radii = rng.uniform(0.5, 2.0, size=(objects, frames))
    else:
        raise ValueError(f"unknown profile: {profile}")
    return centers, radii


def measure(centers: np.ndarray, radii: np.ndarray, repeats: int) -> dict[str, object]:
    exact = {tuple(map(int, row)) for row in broad_phase_pairs(centers, radii)}
    elapsed: list[float] = []
    result_counts: list[int] = []
    for _ in range(repeats):
        start = time.perf_counter()
        actual = broad_phase_grid(centers, radii, cell_size=10.0)
        elapsed.append(time.perf_counter() - start)
        actual_set = {tuple(map(int, row)) for row in actual}
        if actual_set != exact:
            raise AssertionError("grid result differs from exact broad-phase oracle")
        result_counts.append(len(actual_set))
    tracemalloc.start()
    traced_result = broad_phase_grid(centers, radii, cell_size=10.0)
    _, peak_allocated_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    objects, frames, _ = centers.shape
    shared_bucket_checks = frames * objects * (objects - 1) // 2
    bucket_sizes: list[int] = []
    for ti in range(frames):
        buckets: dict[tuple[int, int], list[int]] = {}
        for i in range(objects):
            x, y = centers[i, ti]
            r = radii[i, ti]
            x0 = int(np.floor((x - r) / 10.0))
            x1 = int(np.floor((x + r) / 10.0))
            y0 = int(np.floor((y - r) / 10.0))
            y1 = int(np.floor((y + r) / 10.0))
            for gx in range(x0, x1 + 1):
                for gy in range(y0, y1 + 1):
                    buckets.setdefault((gx, gy), []).append(i)
        bucket_sizes.extend(len(indices) for indices in buckets.values())
    bucket_array = np.asarray(bucket_sizes, dtype=float)
    return {
        "objects": objects,
        "frames": frames,
        "repeats": repeats,
        "p50_seconds": statistics.median(elapsed),
        "p95_seconds": percentile(elapsed, 0.95),
        "p99_seconds": percentile(elapsed, 0.99),
        "min_seconds": min(elapsed),
        "max_seconds": max(elapsed),
        "exact_pair_count_per_run": result_counts,
        "candidate_count_per_run": result_counts,
        "peak_traced_bytes_one_run": peak_allocated_bytes,
        "peak_traced_bytes_per_object": peak_allocated_bytes / max(1, objects),
        "shared_bucket_pair_checks_lower_bound": shared_bucket_checks,
        "bucket_count": int(bucket_array.size),
        "bucket_occupancy_mean": float(np.mean(bucket_array)) if bucket_array.size else 0.0,
        "bucket_occupancy_p95": percentile(bucket_sizes, 0.95) if bucket_sizes else 0.0,
        "bucket_occupancy_max": int(np.max(bucket_array)) if bucket_array.size else 0,
        "candidate_ratio_to_all_pairs": float(len(result_counts) and result_counts[-1] / max(1, shared_bucket_checks)),
        "grid_result_matches_exact_oracle": True,
        "traced_result_shape": list(traced_result.shape),
    }


def compare_baseline(current: dict, baseline_path: Path | None) -> dict[str, object] | None:
    if baseline_path is None or not baseline_path.is_file():
        return None
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    comparison: dict[str, object] = {"baseline": str(baseline_path), "profiles": {}}
    for profile, current_value in current["results"].items():
        old_value = baseline.get("results", {}).get(profile, {}).get("p50_seconds")
        if old_value is None:
            comparison["profiles"][profile] = {"status": "missing_baseline"}
            continue
        ratio = current_value["p50_seconds"] / old_value if old_value else None
        comparison["profiles"][profile] = {
            "baseline_p50_seconds": old_value,
            "current_p50_seconds": current_value["p50_seconds"],
            "ratio": ratio,
            "status": "measured_only",
        }
    return comparison


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", default="50,250,500")
    parser.add_argument("--frames", type=int, default=4)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20261218)
    parser.add_argument("--profiles", default="sparse,dense,cell-boundary,collocated")
    parser.add_argument("--baseline", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    sizes = [int(value) for value in args.sizes.split(",")]
    profiles = [value.strip() for value in args.profiles.split(",") if value.strip()]
    valid_profiles = {"sparse", "dense", "cell-boundary", "collocated"}
    if not sizes or any(size <= 0 for size in sizes) or args.frames <= 0 or args.repeats <= 0:
        parser.error("sizes, frames and repeats must be positive")
    if not profiles or any(profile not in valid_profiles for profile in profiles):
        parser.error(f"profiles must be selected from {sorted(valid_profiles)}")

    results: dict[str, object] = {}
    for profile in profiles:
        for size in sizes:
            key = f"{profile}:{size}"
            centers, radii = make_cloud(size, args.frames, args.seed + size, profile)
            results[key] = measure(centers, radii, args.repeats)
    result: dict[str, object] = {
        "benchmark_scope": "broad_phase_grid scaling and exact-oracle cross-check",
        "not_a_claim": "not real-time certification, safety validation, or representative production load",
        "python": platform.python_version(),
        "numpy": np.__version__,
        "seed": args.seed,
        "profiles": profiles,
        "results": results,
    }
    comparison = compare_baseline(result, args.baseline)
    if comparison is not None:
        result["baseline_comparison"] = comparison
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
