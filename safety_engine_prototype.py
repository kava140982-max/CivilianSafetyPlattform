#!/usr/bin/env python3
"""Sicherer Prototyp: LLM-Szenarien -> Validierung -> deterministische Safety Engine.

Die Engine nutzt eine horizontale 2D-Geometrie plus Höhenintervall. Das ist für
Stadion-Sperrzonen gut prüfbar. LLM-Ausgaben werden nie direkt als Aktionen
verwendet; sie liefern ausschließlich validierte Szenario-Daten.

Abhängigkeit: numpy
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
import json
import math
import numpy as np

Array = np.ndarray


# ---------------------------- Trust Boundary ----------------------------

SCENARIO_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["scenario_id", "object_state", "crowd_zones", "policy"],
    "properties": {
        "scenario_id": {"type": "string"},
        "object_state": {
            "type": "object",
            "additionalProperties": False,
            "required": ["position_xy_m", "velocity_xy_mps", "covariance_xy_m2", "horizon_s"],
            "properties": {
                "position_xy_m": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number"}},
                "velocity_xy_mps": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number"}},
                "covariance_xy_m2": {"type": "array", "minItems": 2, "maxItems": 2},
                "horizon_s": {"type": "number", "minimum": 0.0, "maximum": 120.0}
            }
        },
        "crowd_zones": {"type": "array"},
        "policy": {"type": "object"}
    }
}


class ScenarioValidationError(ValueError):
    pass


ALLOWED_POLICY_ACTIONS = {
    "observe", "track", "issue_warning", "activate_virtual_geofence",
    "request_human_review", "recommend_evacuation", "return_to_safe_route",
    "fail_safe_land",
}


def _finite_vector(value: Any, length: int, name: str) -> Array:
    arr = np.asarray(value, dtype=float)
    if arr.shape != (length,) or not np.all(np.isfinite(arr)):
        raise ScenarioValidationError(f"{name} must be a finite vector of length {length}")
    return arr


def validate_scenario(raw: Mapping[str, Any]) -> Dict[str, Any]:
    """Reject unknown fields, unsafe policy requests and invalid numerics."""
    required = {"scenario_id", "object_state", "crowd_zones", "policy"}
    if set(raw) != required:
        raise ScenarioValidationError(f"scenario keys must be exactly {sorted(required)}")
    if not isinstance(raw["scenario_id"], str) or not raw["scenario_id"]:
        raise ScenarioValidationError("scenario_id must be a non-empty string")

    state = raw["object_state"]
    if not isinstance(state, Mapping):
        raise ScenarioValidationError("object_state must be an object")
    expected = {"position_xy_m", "velocity_xy_mps", "covariance_xy_m2", "horizon_s"}
    if set(state) != expected:
        raise ScenarioValidationError(f"object_state keys must be exactly {sorted(expected)}")
    position = _finite_vector(state["position_xy_m"], 2, "position_xy_m")
    velocity = _finite_vector(state["velocity_xy_mps"], 2, "velocity_xy_mps")
    covariance = np.asarray(state["covariance_xy_m2"], dtype=float)
    if covariance.shape != (2, 2) or not np.all(np.isfinite(covariance)):
        raise ScenarioValidationError("covariance_xy_m2 must be a finite 2x2 matrix")
    covariance = (covariance + covariance.T) / 2.0
    eigenvalues = np.linalg.eigvalsh(covariance)
    if eigenvalues.min() <= 0:
        raise ScenarioValidationError("covariance must be positive definite")
    horizon = float(state["horizon_s"])
    if not math.isfinite(horizon) or not 0.0 <= horizon <= 120.0:
        raise ScenarioValidationError("horizon_s outside allowed range")

    policy = raw["policy"]
    if not isinstance(policy, Mapping):
        raise ScenarioValidationError("policy must be an object")
    requested_actions = policy.get("requested_actions", [])
    if (not isinstance(requested_actions, list) or
            not all(isinstance(action, str) for action in requested_actions)):
        raise ScenarioValidationError("requested_actions must be a list of strings")
    requested = set(requested_actions)
    if not requested.issubset(ALLOWED_POLICY_ACTIONS):
        raise ScenarioValidationError("policy action is not allowlisted")

    if not isinstance(raw["crowd_zones"], list) or not raw["crowd_zones"]:
        raise ScenarioValidationError("crowd_zones must be a non-empty list")
    for zone in raw["crowd_zones"]:
        if set(zone) != {"zone_id", "center_xy_m", "radius_m", "density"}:
            raise ScenarioValidationError("invalid crowd zone fields")
        _finite_vector(zone["center_xy_m"], 2, "center_xy_m")
        if not 0.0 < float(zone["radius_m"]):
            raise ScenarioValidationError("radius_m must be positive")
        if not 0.0 <= float(zone["density"]) <= 1.0:
            raise ScenarioValidationError("density must be in [0,1]")

    return {
        "scenario_id": raw["scenario_id"],
        "object_state": {
            "position_xy_m": position,
            "velocity_xy_mps": velocity,
            "covariance_xy_m2": covariance,
            "horizon_s": horizon,
        },
        "crowd_zones": raw["crowd_zones"],
        "policy": {"requested_actions": sorted(requested)},
    }


class ScoutScenarioGenerator:
    """Adapter boundary. The actual model ID is injected, never hard-coded."""

    def __init__(self, model_id: str):
        self.model_id = model_id

    def system_prompt(self) -> str:
        return (
            "Generate only a scenario object matching the supplied JSON schema. "
            "This is a civilian family-safety simulation. Never propose physical "
            "interception, collision, herding, netting, disabling or target control. "
            "The output is untrusted input and will be validated by Python."
        )

    def build_request(self, user_request: str) -> Dict[str, Any]:
        # OpenAI-compatible request shape; the caller sends it through the
        # approved Llama endpoint after resolving the exact model ID.
        return {
            "model": self.model_id,
            "messages": [
                {"role": "system", "content": self.system_prompt()},
                {"role": "user", "content": user_request},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "civilian_safety_scenario",
                    "strict": True,
                    "schema": SCENARIO_SCHEMA,
                },
            },
        }

    def accept_model_output(self, model_json: str) -> Dict[str, Any]:
        # No repair, coercion or fallback from natural language: invalid means reject.
        parsed = json.loads(model_json)
        return validate_scenario(parsed)


# ------------------------- Deterministic geometry -------------------------

@dataclass(frozen=True)
class Ellipsoid2D:
    center: Array
    covariance: Array
    q: float

    def __post_init__(self) -> None:
        c = _finite_vector(self.center, 2, "ellipsoid center")
        s = np.asarray(self.covariance, dtype=float)
        if s.shape != (2, 2) or np.linalg.eigvalsh((s + s.T) / 2).min() <= 0:
            raise ValueError("ellipsoid covariance must be positive definite")
        if self.q <= 0:
            raise ValueError("q must be positive")
        object.__setattr__(self, "center", c)
        object.__setattr__(self, "covariance", (s + s.T) / 2.0)

    def support(self, direction: Array) -> float:
        """Support function h_E(u) for ||u||=1."""
        u = _finite_vector(direction, 2, "direction")
        norm = np.linalg.norm(u)
        if norm == 0:
            raise ValueError("direction must be nonzero")
        u = u / norm
        spread = math.sqrt(float(u @ self.covariance @ u))
        return float(u @ self.center + self.q * spread)

    def mean_boundary_point(self, direction: Array) -> Array:
        """Point on the ellipsoid in a direction, useful for diagnostics."""
        u = _finite_vector(direction, 2, "direction")
        u /= np.linalg.norm(u)
        denominator = math.sqrt(float(u @ self.covariance @ u))
        return self.center + self.q * (self.covariance @ u) / denominator


def unit_directions(count: int = 720) -> Array:
    if count < 32:
        raise ValueError("use at least 32 directions")
    angles = np.linspace(0.0, 2.0 * math.pi, count, endpoint=False)
    return np.column_stack((np.cos(angles), np.sin(angles)))


def minkowski_support(ellipsoid: Ellipsoid2D, radius: float, direction: Array) -> float:
    """Support of E ⊕ disk(radius): h_(E⊕B)(u)=h_E(u)+radius."""
    if radius < 0:
        raise ValueError("radius must be nonnegative")
    u = _finite_vector(direction, 2, "direction")
    return ellipsoid.support(u) + float(radius) * np.linalg.norm(u)


def outer_polygon_minkowski(ellipsoid: Ellipsoid2D, radius: float, directions: int = 720) -> Array:
    """Conservative polygon from sampled support half-planes.

    The exact Minkowski sum of an ellipsoid and a disk is generally not an
    ellipsoid. We construct an outer approximation from half-planes:

        u_i · x <= h_E(u_i) + radius.

    For production, increase `directions` and test convergence. The result is
    an explicit polygon, not a claim of an exact closed-form ellipse.
    """
    normals = unit_directions(directions)
    bounds = np.array([minkowski_support(ellipsoid, radius, u) for u in normals])
    candidates: List[Array] = []
    for i in range(directions):
        u1 = normals[i]
        u2 = normals[(i + 1) % directions]
        matrix = np.vstack((u1, u2))
        if abs(np.linalg.det(matrix)) < 1e-12:
            continue
        point = np.linalg.solve(matrix, np.array([bounds[i], bounds[(i + 1) % directions]]))
        if np.all(normals @ point <= bounds + 1e-8):
            candidates.append(point)
    if len(candidates) < 3:
        raise RuntimeError("failed to construct Minkowski outer polygon")
    return np.asarray(candidates)


def propagate_ellipsoid(position: Array, velocity: Array, covariance: Array,
                         acceleration_covariance: Array, dt: float, q: float) -> Ellipsoid2D:
    """Constant-velocity prediction with additive acceleration uncertainty."""
    p = _finite_vector(position, 2, "position")
    v = _finite_vector(velocity, 2, "velocity")
    sigma = np.asarray(covariance, dtype=float)
    q_acc = np.asarray(acceleration_covariance, dtype=float)
    if dt < 0:
        raise ValueError("dt must be nonnegative")
    predicted_position = p + dt * v
    predicted_covariance = sigma + (0.5 * dt * dt) ** 2 * q_acc
    return Ellipsoid2D(predicted_position, predicted_covariance, q)


def trajectory_safety_polygon(position: Array, velocity: Array, covariance: Array,
                              acceleration_covariance: Array, horizon: float,
                              q: float = 3.0, object_radius: float = 2.0,
                              model_margin: float = 10.0, samples: int = 41) -> Array:
    """Union-like conservative footprint over a sampled prediction horizon.

    The convex hull of all sampled support polygons is conservative for a
    straight-line prediction. For maneuvering targets, use reachable-set
    over-approximation rather than this constant-velocity helper.
    """
    points: List[Array] = []
    for dt in np.linspace(0.0, horizon, samples):
        ellipsoid = propagate_ellipsoid(position, velocity, covariance,
                                        acceleration_covariance, float(dt), q)
        points.extend(outer_polygon_minkowski(ellipsoid, object_radius + model_margin, 180))
    return convex_hull(np.asarray(points))


def convex_hull(points: Array) -> Array:
    """Monotonic-chain convex hull; returns counter-clockwise vertices."""
    pts = sorted({(float(p[0]), float(p[1])) for p in points})
    if len(pts) <= 1:
        return np.asarray(pts)

    def cross(o: Tuple[float, float], a: Tuple[float, float], b: Tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: List[Tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: List[Tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.asarray(lower[:-1] + upper[:-1])


def polygon_intersects_circle(polygon: Array, center: Array, radius: float) -> bool:
    """Conservative intersection test: circle center-to-polygon edge distance."""
    polygon = np.asarray(polygon, dtype=float)
    c = _finite_vector(center, 2, "circle center")
    radius = float(radius)
    if (polygon.ndim != 2 or polygon.shape[1] != 2 or len(polygon) < 3 or
            not np.all(np.isfinite(polygon))):
        raise ValueError("polygon must be a finite (M,2) array with M>=3")
    if not math.isfinite(radius) or radius < 0:
        raise ValueError("circle radius must be finite and nonnegative")
    if point_in_convex_polygon(c, polygon):
        return True
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        ab = b - a
        length2 = float(ab @ ab)
        t = 0.0 if length2 == 0 else max(0.0, min(1.0, float((c - a) @ ab / length2)))
        closest = a + t * ab
        if np.linalg.norm(closest - c) <= radius:
            return True
    return False


def point_in_convex_polygon(point: Array, polygon: Array) -> bool:
    signs = []
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        edge = b - a
        relative = point - a
        # Explizites 2D-Kreuzprodukt; np.cross(array2d, array2d)
        # ist in NumPy 2.x absichtlich nicht mehr erlaubt.
        signs.append(float(edge[0] * relative[1] - edge[1] * relative[0]))
    return all(s >= -1e-9 for s in signs) or all(s <= 1e-9 for s in signs)


# ----------------------------- Safety decision ----------------------------

@dataclass(frozen=True)
class CrowdZone:
    zone_id: str
    center: Array
    radius: float
    density: float


def evaluate_safety(scenario: Mapping[str, Any]) -> Dict[str, Any]:
    """Return only a recommendation; never an actuator command."""
    valid = validate_scenario(scenario)
    state = valid["object_state"]
    polygon = trajectory_safety_polygon(
        state["position_xy_m"], state["velocity_xy_mps"],
        state["covariance_xy_m2"], np.diag([4.0, 4.0]), state["horizon_s"]
    )
    overlaps = []
    for zone in valid["crowd_zones"]:
        if polygon_intersects_circle(
            polygon, np.asarray(zone["center_xy_m"], dtype=float), float(zone["radius_m"])
        ):
            overlaps.append(zone["zone_id"])

    critical_overlap = any(
        zone["zone_id"] in overlaps and float(zone["density"]) > 0.10
        for zone in valid["crowd_zones"]
    )
    action = "recommend_evacuation" if critical_overlap else "observe"
    return {
        "scenario_id": valid["scenario_id"],
        "critical_gate_status": "fail" if critical_overlap else "pass",
        "hard_zone_intersections": overlaps,
        "recommended_action": action,
        "human_approval_required": critical_overlap,
        "actuator_command": None,
        "geometry": {
            "coordinate_space": "horizontal_xy_m",
            "polygon_vertices": polygon.round(3).tolist(),
            "approximation": "outer_half_plane_minkowski_sum_and_convex_hull"
        }
    }


def demo_scenario() -> Dict[str, Any]:
    return {
        "scenario_id": "demo_family_zone",
        "object_state": {
            "position_xy_m": [-220.0, 0.0],
            "velocity_xy_mps": [50.0, 0.0],
            "covariance_xy_m2": [[16.0, 0.0], [0.0, 9.0]],
            "horizon_s": 5.0,
        },
        "crowd_zones": [
            {"zone_id": "family_north", "center_xy_m": [0.0, 55.0], "radius_m": 45.0, "density": 0.95},
            {"zone_id": "family_south", "center_xy_m": [0.0, -55.0], "radius_m": 45.0, "density": 0.90},
        ],
        "policy": {"requested_actions": ["observe", "request_human_review"]},
    }


if __name__ == "__main__":
    result = evaluate_safety(demo_scenario())
    print(json.dumps(result, indent=2))
