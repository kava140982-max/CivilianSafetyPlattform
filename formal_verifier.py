#!/usr/bin/env python3
"""Formale, modellbedingte Kollisionsprüfung mit Z3.

Z3 ist optional: pip install z3-solver

Die Funktion beweist Disjunktheit konservativer Außenpolygone. Wenn der Solver
UNSAT liefert, gibt es im geprüften Modell keinen gemeinsamen Punkt. SAT oder
UNKNOWN ist niemals eine Freigabe; es führt zu REVIEW bzw. zur genaueren
numerischen Prüfung.
"""
from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple


def _require_z3():
    try:
        import z3
        return z3
    except ImportError as exc:
        raise RuntimeError("Install z3-solver to run formal verification") from exc


def _ccw(a, b, c) -> float:
    return float((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def ensure_ccw(polygon):
    area2 = sum(
        float(a[0] * b[1] - b[0] * a[1])
        for a, b in zip(polygon, polygon[1:].tolist() + polygon[:1].tolist())
    )
    return polygon if area2 >= 0 else polygon[::-1]


def _real(z3, value: float):
    # Decimal strings avoid binary float repr artifacts as much as possible.
    return z3.RealVal(f"{float(value):.12g}")


def polygon_membership(z3, x, y, polygon) -> List:
    """Half-plane constraints for a convex CCW polygon."""
    poly = ensure_ccw(polygon)
    constraints = []
    for a, b in zip(poly, np_roll(poly)):
        ex = _real(z3, b[0] - a[0])
        ey = _real(z3, b[1] - a[1])
        ax = _real(z3, a[0])
        ay = _real(z3, a[1])
        # cross(edge, point-a) >= 0
        constraints.append(ex * (y - ay) - ey * (x - ax) >= 0)
    return constraints


def np_roll(poly):
    return list(poly[1:]) + [poly[0]]


def prove_disjoint(poly_a, poly_b, timeout_ms: int = 20) -> str:
    """Return PROVED_DISJOINT, COLLISION_POSSIBLE or UNKNOWN."""
    z3 = _require_z3()
    x, y = z3.Reals("collision_x collision_y")
    solver = z3.Solver()
    solver.set(timeout=int(timeout_ms))
    solver.add(*(polygon_membership(z3, x, y, poly_a) + polygon_membership(z3, x, y, poly_b)))
    result = solver.check()
    if result == z3.unsat:
        return "PROVED_DISJOINT"
    if result == z3.sat:
        return "COLLISION_POSSIBLE"
    return "UNKNOWN"


def verify_time_layers(layers_a: Sequence, layers_b: Sequence, timeout_ms: int = 20) -> Tuple[str, List[dict]]:
    """Check every aligned time layer; never converts UNKNOWN to PASS."""
    if len(layers_a) != len(layers_b):
        raise ValueError("time layers must be aligned")
    results = []
    overall = "PROVED_DISJOINT"
    for index, (a, b) in enumerate(zip(layers_a, layers_b)):
        status = prove_disjoint(a["polygon_xy_m"], b["polygon_xy_m"], timeout_ms)
        results.append({"layer": index, "time_s": a["time_s"], "status": status})
        if status == "COLLISION_POSSIBLE":
            overall = "COLLISION_POSSIBLE"
        elif status == "UNKNOWN" and overall == "PROVED_DISJOINT":
            overall = "UNKNOWN"
    return overall, results
