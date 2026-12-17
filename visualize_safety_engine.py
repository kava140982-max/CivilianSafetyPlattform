#!/usr/bin/env python3
"""Visualisiert die Geometrie des sicheren Safety-Engine-Prototyps."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
import numpy as np

from safety_engine_prototype import (
    Ellipsoid2D,
    demo_scenario,
    outer_polygon_minkowski,
    propagate_ellipsoid,
    trajectory_safety_polygon,
)


def ellipse_points(ellipsoid: Ellipsoid2D, count: int = 360) -> np.ndarray:
    angles = np.linspace(0, 2 * np.pi, count)
    unit = np.vstack((np.cos(angles), np.sin(angles)))
    # E = center + q * sqrt(Sigma) * unit circle
    values, vectors = np.linalg.eigh(ellipsoid.covariance)
    sqrt_cov = vectors @ np.diag(np.sqrt(values)) @ vectors.T
    return ellipsoid.center[:, None] + ellipsoid.q * sqrt_cov @ unit


def make_plot(output: str = "safety_geometry.png") -> None:
    scenario = demo_scenario()
    state = scenario["object_state"]
    position = state["position_xy_m"]
    velocity = state["velocity_xy_mps"]
    covariance = state["covariance_xy_m2"]
    acceleration_covariance = np.diag([4.0, 4.0])
    horizon = state["horizon_s"]
    q = 3.0
    margin = 12.0

    initial = Ellipsoid2D(np.asarray(position), np.asarray(covariance), q)
    minkowski = outer_polygon_minkowski(initial, margin, directions=720)
    safety_polygon = trajectory_safety_polygon(
        position, velocity, covariance, acceleration_covariance,
        horizon, q=q, object_radius=2.0, model_margin=10.0, samples=41,
    )

    fig, ax = plt.subplots(figsize=(11, 8), constrained_layout=True)
    ax.set_title("Deterministische Safety Engine: Unsicherheit und Minkowski-Sicherheitszone")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.set_aspect("equal", adjustable="box")

    # Familienzonen
    for zone in scenario["crowd_zones"]:
        center = zone["center_xy_m"]
        circle = Circle(
            center, zone["radius_m"],
            facecolor="#f6c453", edgecolor="#9b5d00", alpha=0.28,
            label=f"Familienzone: {zone['zone_id']} (Dichte {zone['density']:.2f})",
        )
        ax.add_patch(circle)

    # Dynamische Sperrfläche über den gesamten Prognosehorizont
    ax.add_patch(Polygon(
        safety_polygon, closed=True, facecolor="#d62728", edgecolor="#8c1d1d",
        alpha=0.22, linewidth=2.0, label="dynamische Sperrfläche (konservativ)",
    ))

    # Ellipsoid und statische Minkowski-Summe am Startpunkt
    ellipse = ellipse_points(initial)
    ax.plot(ellipse[0], ellipse[1], color="#1f77b4", linewidth=2,
            label="3σ-Unsicherheitsellipsoid")
    ax.add_patch(Polygon(
        minkowski, closed=True, fill=False, edgecolor="#2ca02c", linewidth=2,
        linestyle="--", label="Ellipsoid ⊕ Sicherheitsdisk")
    )

    # Mittlere Flugbahn und diskrete Ellipsoidzentren
    times = np.linspace(0, horizon, 41)
    centers = np.array([np.asarray(position) + t * np.asarray(velocity) for t in times])
    ax.plot(centers[:, 0], centers[:, 1], color="#111111", linestyle=":",
            linewidth=1.5, label="mittlere Flugbahn")
    ax.scatter([position[0]], [position[1]], color="#1f77b4", zorder=5, label="Startmittelwert")
    ax.scatter([centers[-1, 0]], [centers[-1, 1]], color="#d62728", zorder=5, label="Endmittelwert")

    ax.legend(loc="upper left", fontsize=8)
    ax.grid(True, alpha=0.25)
    ax.autoscale(enable=True, tight=False)
    ax.margins(0.12)
    output_path = Path(output)
    fig.savefig(output_path, dpi=160)
    print(f"Visualisierung geschrieben: {output_path.resolve()}")


if __name__ == "__main__":
    make_plot()
