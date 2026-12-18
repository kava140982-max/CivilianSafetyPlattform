#!/usr/bin/env python3
"""Schneller Batch-Pfad für viele Objekte.

Die Ellipsoide werden für den Broad Phase durch umschließende Kreise ersetzt:
r_unc = q * sqrt(lambda_max(Sigma)). Das ist konservativ, da der Kreis das
Ellipsoid vollständig enthält. Es werden keine Kollisionskandidaten verworfen;
die präzisere Polygon-/Z3-Prüfung kann anschließend nur Kandidaten reduzieren.
"""
from __future__ import annotations

from typing import Tuple
import math
import numpy as np

from validation_contracts import (
    MAX_ABS_COORDINATE_M,
    MAX_ACCELERATION_MPS2,
    MAX_FORECAST_STEPS,
    MAX_OBJECTS,
    MAX_RADIUS_M,
    MAX_TIME_SECONDS,
    numeric_error,
    shape_error,
)


def batch_reachability(
    positions: np.ndarray,
    velocities: np.ndarray,
    covariances: np.ndarray,
    times: np.ndarray,
    max_acceleration: np.ndarray,
    wind_xy: np.ndarray = np.zeros(2),
    wind_uncertainty_mps: float = 0.0,
    visibility_m: float = 10000.0,
    interference: float = 0.0,
    q: float = 3.0,
    object_radius_m: float = 2.0,
    model_margin_m: float = 10.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Return centers[N,K,2] and enclosing radii[N,K]."""
    p = np.asarray(positions, dtype=np.float64)
    v = np.asarray(velocities, dtype=np.float64)
    cov = np.asarray(covariances, dtype=np.float64)
    t = np.asarray(times, dtype=np.float64)
    a = np.asarray(max_acceleration, dtype=np.float64).ravel()
    wind = np.asarray(wind_xy, dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != 2 or p.shape[0] == 0 or v.shape != p.shape:
        raise shape_error("positions/velocities", "positions and velocities must have shape (N,2)")
    if p.shape[0] > MAX_OBJECTS:
        raise numeric_error("positions", f"object count exceeds {MAX_OBJECTS}", p.shape[0])
    if cov.shape != (p.shape[0], 2, 2) or a.shape != (p.shape[0],):
        raise shape_error("covariances/max_acceleration", "covariances must be (N,2,2), acceleration must be (N,)")
    if t.ndim != 1 or t.size == 0 or not np.all(np.isfinite(t)):
        raise shape_error("times", "times must be a non-empty finite 1-D array")
    if t.size > MAX_FORECAST_STEPS:
        raise numeric_error("times", f"forecast length exceeds {MAX_FORECAST_STEPS}", t.size)
    if t.size > 1 and np.any(np.diff(t) <= 0):
        raise numeric_error("times", "times must be strictly increasing")
    if wind.shape != (2,):
        raise shape_error("wind_xy", "wind_xy must have shape (2,)")
    scalar_values = {
        "wind_uncertainty_mps": wind_uncertainty_mps,
        "visibility_m": visibility_m,
        "interference": interference,
        "q": q,
        "object_radius_m": object_radius_m,
        "model_margin_m": model_margin_m,
    }
    if (np.any(~np.isfinite(p)) or np.any(~np.isfinite(v)) or np.any(~np.isfinite(a)) or
            np.any(~np.isfinite(cov)) or np.any(~np.isfinite(wind))):
        raise numeric_error("state", "state contains non-finite values")
    if np.any(np.abs(a) > MAX_ACCELERATION_MPS2):
        raise numeric_error("max_acceleration", "exceeds explicit numerical maximum")
    invalid_scalar = next(
        (name for name, value in scalar_values.items() if not np.isfinite(float(value))),
        None,
    )
    if invalid_scalar is not None:
        raise numeric_error(invalid_scalar, f"{invalid_scalar} must be finite")
    if np.any(np.linalg.eigvalsh((cov + cov.transpose(0, 2, 1)) / 2.0) <= 0):
        raise numeric_error("covariances", "all covariance matrices must be positive definite")
    if (np.any(t < 0) or np.any(a < 0) or q <= 0 or
            wind_uncertainty_mps < 0 or visibility_m <= 0 or
            interference < 0 or interference > 1 or
            object_radius_m < 0 or model_margin_m < 0):
        raise numeric_error("model_parameters", "invalid time, acceleration or quantile")
    if np.any(t > MAX_TIME_SECONDS):
        raise numeric_error("times", f"must not exceed {MAX_TIME_SECONDS} seconds")
    if np.any(a > MAX_ACCELERATION_MPS2) or object_radius_m > MAX_RADIUS_M or model_margin_m > MAX_RADIUS_M:
        raise numeric_error("model_parameters", "exceeds explicit numerical maximum")

    visibility_factor = 1.0 + min(4.0, 1000.0 / max(float(visibility_m), 1.0))
    interference_factor = 1.0 + 2.0 * float(interference)
    eig_max = np.linalg.eigvalsh((cov + cov.transpose(0, 2, 1)) / 2.0)[:, -1]
    # [N,K,2], [N,K]
    centers = p[:, None, :] + (v + wind)[..., None, :] * t[None, :, None]
    wind_sigma = float(wind_uncertainty_mps) * t[None, :]
    uncertainty_radius = q * np.sqrt(eig_max[:, None] * visibility_factor * interference_factor + wind_sigma**2)
    maneuver_radius = 0.5 * a[:, None] * t[None, :] ** 2
    radii = uncertainty_radius + maneuver_radius + float(object_radius_m) + float(model_margin_m)
    if not np.all(np.isfinite(centers)) or not np.all(np.isfinite(radii)):
        raise numeric_error("reachability", "reachability computation produced non-finite values")
    return centers, radii


def broad_phase_pairs(centers: np.ndarray, radii: np.ndarray) -> np.ndarray:
    """Return [time, i, j] pairs whose conservative disks may overlap."""
    centers = np.asarray(centers, dtype=np.float64)
    radii = np.asarray(radii, dtype=np.float64)
    if (centers.ndim != 3 or centers.shape[2] != 2 or centers.shape[0] == 0 or
            radii.shape != centers.shape[:2] or not np.all(np.isfinite(centers)) or
            not np.all(np.isfinite(radii)) or np.any(radii < 0)):
        raise shape_error("centers/radii", "centers/radii have invalid shape or non-finite/negative values")
    if np.any(np.abs(centers) > MAX_ABS_COORDINATE_M):
        raise numeric_error("centers", "exceeds explicit numerical maximum")
    n, k, _ = centers.shape
    result = []
    for ti in range(k):
        delta = centers[:, ti, None, :] - centers[None, :, ti, :]
        distances2 = np.einsum("ijk,ijk->ij", delta, delta)
        threshold = radii[:, ti, None] + radii[None, :, ti]
        ii, jj = np.where(np.triu((distances2 <= threshold**2), k=1))
        result.extend((ti, int(i), int(j)) for i, j in zip(ii, jj))
    return np.asarray(result, dtype=np.int64).reshape(-1, 3)


def broad_phase_grid(centers: np.ndarray, radii: np.ndarray, cell_size: float | None = None) -> np.ndarray:
    """Spatial-hash broad phase; conservative and usually subquadratic.

    Every disk is inserted into all grid cells touched by its bounding box.
    Therefore a potentially overlapping pair shares at least one cell and is
    never dropped. Exact disk tests are performed after candidate generation.
    """
    centers = np.asarray(centers, dtype=np.float64)
    radii = np.asarray(radii, dtype=np.float64)
    if (centers.ndim != 3 or centers.shape[2] != 2 or
            radii.shape != centers.shape[:2] or
            not np.all(np.isfinite(centers)) or not np.all(np.isfinite(radii)) or
            np.any(radii < 0)):
        raise shape_error("centers/radii", "centers/radii have invalid shape or non-finite/negative values")
    if np.any(np.abs(centers) > MAX_ABS_COORDINATE_M):
        raise numeric_error("centers", "exceeds explicit numerical maximum")
    n, k, _ = centers.shape
    if n == 0 or k == 0:
        return np.empty((0, 3), dtype=np.int64)
    if cell_size is None:
        cell_size = max(1.0, float(np.max(radii)))
    if not np.isfinite(float(cell_size)) or cell_size <= 0:
        raise numeric_error("cell_size", "cell_size must be finite and positive")
    if cell_size > MAX_RADIUS_M:
        raise numeric_error("cell_size", f"must not exceed {MAX_RADIUS_M}")
    result = set()
    for ti in range(k):
        buckets: dict[tuple[int, int], list[int]] = {}
        for i in range(n):
            x, y = centers[i, ti]
            r = radii[i, ti]
            x0 = math.floor((x - r) / cell_size)
            x1 = math.floor((x + r) / cell_size)
            y0 = math.floor((y - r) / cell_size)
            y1 = math.floor((y + r) / cell_size)
            for gx in range(x0, x1 + 1):
                for gy in range(y0, y1 + 1):
                    buckets.setdefault((gx, gy), []).append(i)
        for indices in buckets.values():
            for offset, i in enumerate(indices):
                for j in indices[offset + 1:]:
                    if i == j:
                        continue
                    lo, hi = sorted((i, j))
                    delta = centers[lo, ti] - centers[hi, ti]
                    limit = radii[lo, ti] + radii[hi, ti]
                    if float(delta @ delta) <= limit * limit:
                        result.add((ti, lo, hi))
    return np.asarray(sorted(result), dtype=np.int64).reshape(-1, 3)
