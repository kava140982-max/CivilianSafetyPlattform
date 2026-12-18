#!/usr/bin/env python3
"""End-to-End-Prototyp einer fail-closed Safety Pipeline.

Pipeline:
  Input -> schema/numeric validation -> dynamics monitor -> reachability
  -> broad phase -> conservative swept geometry -> Z3 -> decision state.

Dies ist ein Simulations- und Prüfprototyp. Er erzeugt keine Aktuatorbefehle.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional, Tuple
import json
import math
import numpy as np

from realtime_reachability import batch_reachability, broad_phase_pairs
from sweep_and_broadphase import swept_polygon
from formal_verifier import prove_disjoint
from validation_contracts import (
    MAX_ACCELERATION_MPS2,
    MAX_OBJECTS,
    MAX_SPEED_MPS,
    numeric_error,
    shape_error,
    SafetyValidationError,
)


class DecisionState(str, Enum):
    PASS = "PASS"
    REVIEW = "REVIEW"
    MODEL_INVALID = "MODEL_INVALID"
    COLLISION_POSSIBLE = "COLLISION_POSSIBLE"
    FAIL_CLOSED = "FAIL_CLOSED"


DECISION_STATUS_CODES = {
    DecisionState.PASS: "SAFETY_PASS",
    DecisionState.REVIEW: "SAFETY_REVIEW_REQUIRED",
    DecisionState.MODEL_INVALID: "MODEL_INVALID",
    DecisionState.COLLISION_POSSIBLE: "COLLISION_POSSIBLE",
    DecisionState.FAIL_CLOSED: "FAIL_CLOSED",
}


@dataclass(frozen=True)
class DynamicsBounds:
    max_speed_mps: np.ndarray
    max_acceleration_mps2: np.ndarray
    max_jerk_mps3: Optional[np.ndarray] = None


@dataclass
class SafetyDecision:
    state: DecisionState
    human_review_required: bool
    actuator_command: None
    reasons: List[str]
    checked_pairs: int
    solver_unknown_pairs: int
    model_invalid_objects: List[int]
    proof_records: List[Dict[str, Any]]

    @property
    def status_code(self) -> str:
        """Stable machine-readable code while preserving the legacy JSON shape."""
        return DECISION_STATUS_CODES[self.state]

    def to_json(self) -> str:
        data = asdict(self)
        data["state"] = self.state.value
        return json.dumps(data, indent=2)


def _safe_review(reason: str, **details: Any) -> SafetyDecision:
    return SafetyDecision(
        state=DecisionState.REVIEW,
        human_review_required=True,
        actuator_command=None,
        reasons=[reason] + [f"{key}={value}" for key, value in details.items()],
        checked_pairs=0,
        solver_unknown_pairs=0,
        model_invalid_objects=[],
        proof_records=[],
    )


def _fail_closed(reason: str, **details: Any) -> SafetyDecision:
    return SafetyDecision(
        state=DecisionState.FAIL_CLOSED,
        human_review_required=True,
        actuator_command=None,
        reasons=[reason] + [f"{key}={value}" for key, value in details.items()],
        checked_pairs=0,
        solver_unknown_pairs=0,
        model_invalid_objects=[],
        proof_records=[],
    )


def validate_model_bounds(bounds: DynamicsBounds, n: int) -> None:
    if (isinstance(n, (bool, np.bool_)) or
            not isinstance(n, (int, np.integer)) or n <= 0):
        raise numeric_error("n", "n must be a positive integer object count")
    n = int(n)
    if n > MAX_OBJECTS:
        raise numeric_error("n", f"must not exceed {MAX_OBJECTS}", n)
    for name, value in (("max_speed_mps", bounds.max_speed_mps),
                        ("max_acceleration_mps2", bounds.max_acceleration_mps2)):
        arr = np.asarray(value, dtype=float)
        if arr.shape != (n,) or not np.all(np.isfinite(arr)) or np.any(arr < 0):
            raise numeric_error(name, f"invalid {name}")
        if np.any(arr > (MAX_SPEED_MPS if name == "max_speed_mps" else MAX_ACCELERATION_MPS2)):
            raise numeric_error(name, f"invalid {name}: exceeds explicit numerical maximum")
    if bounds.max_jerk_mps3 is not None:
        arr = np.asarray(bounds.max_jerk_mps3, dtype=float)
        if arr.shape != (n,) or not np.all(np.isfinite(arr)) or np.any(arr < 0):
            raise numeric_error("max_jerk_mps3", "invalid max_jerk_mps3")


def validate_dynamics(
    positions: np.ndarray,
    velocities: np.ndarray,
    previous_velocities: Optional[np.ndarray],
    dt_s: float,
    bounds: DynamicsBounds,
    tolerance: float = 1e-9,
) -> List[int]:
    """Return object IDs violating declared speed/acceleration assumptions."""
    if (isinstance(tolerance, (bool, np.bool_)) or
            not isinstance(tolerance, (int, float, np.integer, np.floating))):
        raise numeric_error("tolerance", "tolerance must be finite and non-negative")
    tolerance = float(tolerance)
    if not math.isfinite(tolerance) or tolerance < 0:
        raise numeric_error("tolerance", "tolerance must be finite and non-negative")
    p = np.asarray(positions, dtype=float)
    v = np.asarray(velocities, dtype=float)
    if p.ndim != 2 or p.shape[1] != 2 or v.shape != p.shape:
        raise shape_error("positions/velocities", "positions/velocities must be (N,2)")
    n = len(p)
    validate_model_bounds(bounds, n)
    if (not np.all(np.isfinite(p)) or not np.all(np.isfinite(v)) or
            not math.isfinite(float(dt_s)) or dt_s <= 0):
        raise numeric_error("state/dt_s", "non-finite state or invalid dt")
    invalid = set(np.where(np.linalg.norm(v, axis=1) > bounds.max_speed_mps + tolerance)[0].tolist())
    if previous_velocities is not None:
        previous = np.asarray(previous_velocities, dtype=float)
        if previous.shape != v.shape or not np.all(np.isfinite(previous)):
            raise shape_error("previous_velocities", "invalid previous velocities")
        estimated_acceleration = np.linalg.norm((v - previous) / dt_s, axis=1)
        invalid.update(np.where(estimated_acceleration > bounds.max_acceleration_mps2 + tolerance)[0].tolist())
    return sorted(invalid)


def _square_outer_polygon(center: np.ndarray, radius: float) -> np.ndarray:
    """Axis-aligned square containing the radius disk."""
    x, y = map(float, center)
    r = float(radius)
    return np.array([[x-r, y-r], [x+r, y-r], [x+r, y+r], [x-r, y+r]], dtype=float)


def run_pipeline(
    positions: np.ndarray,
    velocities: np.ndarray,
    covariances: np.ndarray,
    previous_velocities: Optional[np.ndarray],
    times: np.ndarray,
    bounds: DynamicsBounds,
    dt_s: float,
    z3_timeout_ms: int = 100,
) -> SafetyDecision:
    """Execute the full fail-closed pipeline for one frame."""
    try:
        p = np.asarray(positions, dtype=float)
        v = np.asarray(velocities, dtype=float)
        cov = np.asarray(covariances, dtype=float)
    except Exception as exc:
        return _fail_closed("INPUT_NORMALIZATION_ERROR", error=type(exc).__name__)
    if (isinstance(z3_timeout_ms, bool) or
            not isinstance(z3_timeout_ms, (int, np.integer)) or z3_timeout_ms <= 0):
        return _fail_closed("INVALID_SOLVER_TIMEOUT")
    try:
        invalid = validate_dynamics(p, v, previous_velocities, dt_s, bounds)
    except (TypeError, ValueError, FloatingPointError, MemoryError) as exc:
        error_name = "ValueError" if isinstance(exc, SafetyValidationError) else type(exc).__name__
        return _fail_closed("INPUT_OR_MODEL_VALIDATION_ERROR", error=error_name)
    if invalid:
        return SafetyDecision(
            state=DecisionState.MODEL_INVALID,
            human_review_required=True,
            actuator_command=None,
            reasons=["DYNAMIC_BOUND_VIOLATION", "reachability_model_not_trusted"],
            checked_pairs=0,
            solver_unknown_pairs=0,
            model_invalid_objects=invalid,
            proof_records=[],
        )
    try:
        centers, radii = batch_reachability(
            p, v, cov, times, bounds.max_acceleration_mps2,
        )
        candidates = broad_phase_pairs(centers, radii)
        forecast_times = np.asarray(times, dtype=np.float64)
        sweep_dt_s = (float(np.max(np.diff(forecast_times)))
                      if forecast_times.size > 1 else float(dt_s))
    except (TypeError, ValueError, FloatingPointError, np.linalg.LinAlgError, MemoryError) as exc:
        return _fail_closed("REACHABILITY_COMPUTATION_ERROR", error=type(exc).__name__)

    unknown = 0
    records: List[Dict[str, Any]] = []
    for ti, i, j in candidates:
        # Use conservative disk-containing squares at the candidate layer.
        poly_i = _square_outer_polygon(centers[i, ti], radii[i, ti])
        poly_j = _square_outer_polygon(centers[j, ti], radii[j, ti])
        try:
            swept_i = swept_polygon(poly_i, bounds.max_speed_mps[i], bounds.max_acceleration_mps2[i], sweep_dt_s)
            swept_j = swept_polygon(poly_j, bounds.max_speed_mps[j], bounds.max_acceleration_mps2[j], sweep_dt_s)
            status = prove_disjoint(swept_i, swept_j, timeout_ms=z3_timeout_ms)
        except (RuntimeError, ValueError, TypeError, FloatingPointError, MemoryError, np.linalg.LinAlgError) as exc:
            status = "UNKNOWN"
            records.append({"time_index": int(ti), "object_a": int(i), "object_b": int(j), "status": status, "error": type(exc).__name__})
        else:
            records.append({"time_index": int(ti), "object_a": int(i), "object_b": int(j), "status": status})
        if status == "COLLISION_POSSIBLE":
            return SafetyDecision(
                DecisionState.COLLISION_POSSIBLE, True, None,
                ["Z3_FOUND_INTERSECTION_OF_CONSERVATIVE_SWEPT_SETS"],
                len(candidates), unknown, [], records,
            )
        if status != "PROVED_DISJOINT":
            unknown += 1

    if unknown:
        return SafetyDecision(
            DecisionState.REVIEW, True, None,
            ["Z3_UNKNOWN_OR_TIMEOUT", "no_automatic_clearance"],
            len(candidates), unknown, [], records,
        )
    return SafetyDecision(
        DecisionState.PASS, False, None, ["ALL_CHECKED_CONSERVATIVE_SETS_DISJOINT"],
        len(candidates), 0, [], records,
    )


def demo_inputs(n: int = 4) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, DynamicsBounds]:
    positions = np.array([[-100.0 + 60.0*i, 100.0] for i in range(n)])
    velocities = np.zeros((n, 2), dtype=float)
    covariances = np.tile(np.diag([1.0, 1.0]), (n, 1, 1))
    previous = np.zeros_like(velocities)
    bounds = DynamicsBounds(np.full(n, 25.0), np.full(n, 5.0))
    return positions, velocities, covariances, previous, bounds


if __name__ == "__main__":
    p, v, c, prev, b = demo_inputs()
    decision = run_pipeline(p, v, c, prev, np.linspace(0.0, 0.5, 3), b, 0.1)
    print(decision.to_json())
