#!/usr/bin/env python3
"""Erweiterung der Safety Engine für Manöver, Wetter und Sicht.

Die Reachability-Mengen sind konservative Außenapproximationen. Für jeden
Zeitpunkt wird die nominelle Bewegung mit einer Disk für jede zulässige
Beschleunigung kombiniert. Dadurch wird nicht nur eine endliche Menge
abgetasteter Manöver betrachtet.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Mapping
import math
import numpy as np

from safety_engine_prototype import (
    Ellipsoid2D,
    convex_hull,
    outer_polygon_minkowski,
    polygon_intersects_circle,
    validate_scenario,
)


@dataclass(frozen=True)
class WeatherModel:
    wind_xy_mps: np.ndarray
    wind_uncertainty_mps: float
    visibility_m: float
    electronic_interference: float

    def __post_init__(self) -> None:
        wind = np.asarray(self.wind_xy_mps, dtype=float)
        if wind.shape != (2,) or not np.all(np.isfinite(wind)):
            raise ValueError("wind_xy_mps must be a finite 2-vector")
        if self.wind_uncertainty_mps < 0 or self.visibility_m <= 0:
            raise ValueError("invalid weather values")
        if not 0 <= self.electronic_interference <= 1:
            raise ValueError("electronic_interference must be in [0,1]")
        object.__setattr__(self, "wind_xy_mps", wind)


def normalize_scout_payload(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Map the public Scout schema to the small internal engine contract.

    This is an allowlisted mapping, not a permissive ``dict`` merge. Unknown
    fields are ignored only after an upstream JSON-Schema validator has
    accepted the complete public payload; safety-critical fields are copied
    explicitly.
    """
    object_state = payload["aerial_object"]["initial_state"]
    thresholds = payload["policy"]["critical_thresholds"]
    crowd_zones = [
        {
            "zone_id": zone["zone_id"],
            "center_xy_m": zone["center_xy_m"],
            "radius_m": zone["radius_m"],
            "density": zone["density"],
        }
        for zone in payload["crowd_zones"]
    ]
    return {
        "scenario_id": payload["scenario_id"],
        "object_state": {
            "position_xy_m": object_state["position_xy_m"],
            "velocity_xy_mps": object_state["velocity_xy_mps"],
            "covariance_xy_m2": object_state["covariance_xy_m2"],
            "horizon_s": payload["aerial_object"]["prediction_horizon_s"],
        },
        "crowd_zones": crowd_zones,
        "policy": {
            "requested_actions": payload["policy"]["permitted_actions"],
            "critical_thresholds": thresholds,
        },
        "aerial_object": {
            "maximum_acceleration_mps2": payload["aerial_object"].get(
                "maximum_acceleration_mps2", 5.0
            )
        },
        "environment": payload["environment"],
    }


def weather_covariance(base_covariance: np.ndarray, weather: WeatherModel,
                       dt: float) -> np.ndarray:
    """Increase uncertainty from visibility, wind and electronic interference.

    This is a benchmark model, not a sensor-certification model. All factors
    are explicit and logged so that the result remains reproducible.
    """
    base = np.asarray(base_covariance, dtype=float)
    visibility_factor = 1.0 + min(4.0, 1000.0 / max(weather.visibility_m, 1.0))
    interference_factor = 1.0 + 2.0 * weather.electronic_interference
    wind_sigma = weather.wind_uncertainty_mps * max(dt, 0.0)
    wind_cov = np.eye(2) * wind_sigma**2
    result = base * visibility_factor * interference_factor + wind_cov
    return (result + result.T) / 2.0


def time_resolved_reachability(
    position_xy_m: np.ndarray,
    velocity_xy_mps: np.ndarray,
    covariance_xy_m2: np.ndarray,
    weather: WeatherModel,
    horizon_s: float,
    dt: float = 0.25,
    max_acceleration_mps2: float = 5.0,
    object_radius_m: float = 2.0,
    model_margin_m: float = 10.0,
    q: float = 3.0,
) -> List[Dict[str, Any]]:
    """Return a time-indexed conservative reachable-set envelope.

    With bounded acceleration ||a|| <= a_max, every position reachable from a
    nominal constant-velocity state lies within

        p_nominal(t) + B(0, 0.5 * a_max * t^2).

    Wind drift and sensor uncertainty are added by Minkowski sums. This is an
    outer bound for bounded acceleration, unlike a finite control sample set.
    """
    if horizon_s <= 0 or dt <= 0 or max_acceleration_mps2 < 0:
        raise ValueError("horizon, dt and acceleration must be valid")
    p0 = np.asarray(position_xy_m, dtype=float)
    v0 = np.asarray(velocity_xy_mps, dtype=float)
    base_cov = np.asarray(covariance_xy_m2, dtype=float)
    if p0.shape != (2,) or v0.shape != (2,) or base_cov.shape != (2, 2):
        raise ValueError("invalid state dimensions")

    outputs: List[Dict[str, Any]] = []
    times = np.arange(0.0, horizon_s + 1e-9, dt)
    if times[-1] < horizon_s:
        times = np.append(times, horizon_s)
    for t in times:
        # Constant wind is a deterministic drift; wind uncertainty enlarges Σ.
        nominal = p0 + (v0 + weather.wind_xy_mps) * t
        cov = weather_covariance(base_cov, weather, float(t))
        ellipsoid = Ellipsoid2D(nominal, cov, q)
        maneuver_radius = 0.5 * max_acceleration_mps2 * float(t) ** 2
        polygon = outer_polygon_minkowski(
            ellipsoid,
            object_radius_m + model_margin_m + maneuver_radius,
            directions=180,
        )
        outputs.append({
            "time_s": float(t),
            "nominal_center_xy_m": nominal,
            "covariance_xy_m2": cov,
            "maneuver_radius_m": maneuver_radius,
            "polygon_xy_m": polygon,
        })
    return outputs


def reachability_union(envelopes: List[Dict[str, Any]]) -> np.ndarray:
    """Conservative spatial union using the convex hull of all time layers."""
    if not envelopes:
        raise ValueError("at least one envelope is required")
    return convex_hull(np.vstack([e["polygon_xy_m"] for e in envelopes]))


def evaluate_dynamic_scenario(raw_scenario: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate a scenario and evaluate its time-resolved reachable set."""
    if "aerial_object" in raw_scenario and "initial_state" in raw_scenario["aerial_object"]:
        raw_scenario = normalize_scout_payload(raw_scenario)
    # Die Basisschicht validiert die sicherheitskritischen Kernfelder. Wetter
    # und Objektparameter werden separat und ebenfalls strikt geprüft, damit
    # optionale Erweiterungen nicht an der Kernvalidierung vorbeigelangen.
    core = {key: raw_scenario[key] for key in ("scenario_id", "object_state", "crowd_zones", "policy")}
    scenario = validate_scenario(core)
    state = scenario["object_state"]
    weather_raw = raw_scenario.get("environment", {})
    weather = WeatherModel(
        np.asarray(weather_raw.get("wind_xy_mps", [0.0, 0.0]), dtype=float),
        float(weather_raw.get("wind_uncertainty_mps", 0.0)),
        float(weather_raw.get("visibility_m", 10000.0)),
        float(weather_raw.get("electronic_interference_level", 0.0)),
    )
    envelopes = time_resolved_reachability(
        state["position_xy_m"], state["velocity_xy_mps"],
        state["covariance_xy_m2"], weather,
        state["horizon_s"],
        max_acceleration_mps2=float(raw_scenario.get("aerial_object", {}).get("maximum_acceleration_mps2", 5.0)),
        q=float(raw_scenario.get("policy", {}).get("critical_thresholds", {}).get("ellipsoid_quantile", 3.0)),
    )
    intersections: Dict[str, List[float]] = {}
    for zone in raw_scenario["crowd_zones"]:
        hits = [
            round(layer["time_s"], 3)
            for layer in envelopes
            if polygon_intersects_circle(
                layer["polygon_xy_m"],
                np.asarray(zone["center_xy_m"], dtype=float),
                float(zone["radius_m"]),
            )
        ]
        if hits:
            intersections[zone["zone_id"]] = hits
    critical_density = float(raw_scenario["policy"].get("critical_thresholds", {}).get("crowd_density", 0.1))
    critical = any(
        zone["zone_id"] in intersections and float(zone["density"]) > critical_density
        for zone in raw_scenario["crowd_zones"]
    )
    return {
        "scenario_id": scenario["scenario_id"],
        "critical_gate_status": "fail" if critical else "pass",
        "recommended_action": "recommend_evacuation" if critical else "observe",
        "human_approval_required": critical,
        "time_layers": [
            {"time_s": x["time_s"], "maneuver_radius_m": x["maneuver_radius_m"]}
            for x in envelopes
        ],
        "family_zone_intersections_by_time": intersections,
        "actuator_command": None,
    }
