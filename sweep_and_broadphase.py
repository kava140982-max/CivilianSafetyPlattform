#!/usr/bin/env python3
"""Kontinuierliche Zwischenzeit-Marge und dichte Broad Phase.

Die Sweep-Marge ist eine konservative Außenapproximation. Sie beweist nicht,
dass ein beliebig beschleunigendes Objekt sicher ist; die Gültigkeit hängt von
den angegebenen Geschwindigkeits- und Beschleunigungsgrenzen ab.
"""
from __future__ import annotations

import math
from typing import Iterable, List, Optional, Tuple
import numpy as np

from formal_verifier import prove_disjoint


def sweep_margin(max_speed_mps: float, max_acceleration_mps2: float, dt_s: float) -> float:
    """Maximaler Weg innerhalb eines Intervalls unter v/a-Schranken."""
    if min(max_speed_mps, max_acceleration_mps2, dt_s) < 0:
        raise ValueError("speed, acceleration and dt must be nonnegative")
    return max_speed_mps * dt_s + 0.5 * max_acceleration_mps2 * dt_s**2


def _directions(count: int) -> np.ndarray:
    angles = np.linspace(0.0, 2.0 * math.pi, count, endpoint=False)
    return np.column_stack((np.cos(angles), np.sin(angles)))


def _halfplane_intersection(normals: np.ndarray, bounds: np.ndarray) -> np.ndarray:
    """Intersection of cyclically ordered 2D half-planes n_i·x <= b_i."""
    vertices: List[np.ndarray] = []
    count = len(normals)
    for i in range(count):
        j = (i + 1) % count
        matrix = np.vstack((normals[i], normals[j]))
        if abs(np.linalg.det(matrix)) < 1e-12:
            continue
        point = np.linalg.solve(matrix, np.array([bounds[i], bounds[j]]))
        if np.all(normals @ point <= bounds + 1e-8):
            vertices.append(point)
    if len(vertices) < 3:
        raise ValueError("half-plane intersection is empty or degenerate")
    return np.asarray(vertices)


def minkowski_disk_outer_polygon(polygon: np.ndarray, radius: float,
                                 direction_count: int = 720) -> np.ndarray:
    """Outer polygon for P ⊕ disk(radius) via support half-planes.

    For every unit normal u, the exact support value is

        h_(P⊕B)(u) = max_{p∈P}(u·p) + radius.

    The intersection of sampled half-planes contains the exact Minkowski sum.
    Thus the result is conservative for Z3 disjointness proofs.
    """
    polygon = np.asarray(polygon, dtype=float)
    if polygon.ndim != 2 or polygon.shape[1] != 2 or len(polygon) < 3:
        raise ValueError("polygon must have shape (M,2), M>=3")
    if radius < 0:
        raise ValueError("radius must be nonnegative")
    normals = _directions(direction_count)
    bounds = np.max(normals @ polygon.T, axis=1) + radius
    return _halfplane_intersection(normals, bounds)


def swept_polygon(polygon: np.ndarray, max_speed_mps: float,
                  max_acceleration_mps2: float, dt_s: float,
                  direction_count: int = 64) -> np.ndarray:
    """Convert a time-slice polygon into a continuous-interval outer set."""
    delta = sweep_margin(max_speed_mps, max_acceleration_mps2, dt_s)
    return minkowski_disk_outer_polygon(polygon, delta, direction_count)


def prove_swept_disjoint(polygon_a: np.ndarray, polygon_b: np.ndarray,
                         speed_a: float, accel_a: float,
                         speed_b: float, accel_b: float,
                         dt_s: float, timeout_ms: int = 100) -> str:
    """Z3-check two continuously swept outer sets over one interval."""
    swept_a = swept_polygon(polygon_a, speed_a, accel_a, dt_s)
    swept_b = swept_polygon(polygon_b, speed_b, accel_b, dt_s)
    return prove_disjoint(swept_a, swept_b, timeout_ms=timeout_ms)


def blockwise_candidates(centers: np.ndarray, radii: np.ndarray,
                         block_size: int = 256) -> np.ndarray:
    """Broad phase without allocating a full N×N distance matrix.

    `centers` has shape (N,K,2), `radii` shape (N,K). Every block is compared
    with all objects at one time layer. The result is a conservative candidate
    list after exact disk filtering.
    """
    centers = np.asarray(centers, dtype=float)
    radii = np.asarray(radii, dtype=float)
    if centers.ndim != 3 or centers.shape[2] != 2 or radii.shape != centers.shape[:2]:
        raise ValueError("invalid centers/radii shapes")
    n, k, _ = centers.shape
    candidates: List[Tuple[int, int, int]] = []
    for ti in range(k):
        for start in range(0, n, block_size):
            stop = min(n, start + block_size)
            delta = centers[start:stop, ti, None, :] - centers[None, :, ti, :]
            distances2 = np.einsum("bij,bij->bi", delta, delta)
            limits = radii[start:stop, ti, None] + radii[None, :, ti]
            local_i, local_j = np.where(distances2 <= limits**2)
            for i, j in zip(local_i + start, local_j):
                if i < j:
                    candidates.append((ti, int(i), int(j)))
    return np.asarray(sorted(set(candidates)), dtype=np.int64).reshape(-1, 3)


def kdtree_candidates(centers: np.ndarray, radii: np.ndarray) -> np.ndarray:
    """Broad phase using scipy.spatial.cKDTree, if SciPy is installed.

    Query radius is 2*max(radii), so varying-radius pairs are never omitted.
    Exact pair-specific radii are checked after the tree query.
    """
    try:
        from scipy.spatial import cKDTree
    except ImportError as exc:
        raise RuntimeError("Install scipy to use the cKDTree broad phase") from exc
    centers = np.asarray(centers, dtype=float)
    radii = np.asarray(radii, dtype=float)
    n, k, _ = centers.shape
    output: List[Tuple[int, int, int]] = []
    for ti in range(k):
        maximum = float(np.max(radii[:, ti]))
        tree = cKDTree(centers[:, ti, :])
        for i, j in tree.query_pairs(2.0 * maximum):
            delta = centers[i, ti] - centers[j, ti]
            limit = radii[i, ti] + radii[j, ti]
            if float(delta @ delta) <= limit * limit:
                output.append((ti, int(i), int(j)))
    return np.asarray(sorted(output), dtype=np.int64).reshape(-1, 3)
