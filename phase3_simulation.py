#!/usr/bin/env python3
"""Phase 3: reproduzierbare Offline-Simulation und HIL-Testadapter.

Die Komponente modelliert nur synthetische Zustände. Sie besitzt keine
Flugsteuerungs- oder Netzwerkfunktion.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import time
from typing import Any, Callable, Iterable, Mapping, Protocol

import numpy as np

from realtime_reachability import batch_reachability


class FaultType(StrEnum):
    NONE = "none"
    SENSOR_DEGRADATION = "sensor_degradation"
    GNSS_JUMP = "gnss_jump"
    C2_LOSS = "communication_loss"
    BATTERY_RESERVE = "battery_reserve_warning"
    WEATHER_DEGRADATION = "weather_degradation"


@dataclass(frozen=True)
class TwinConfig:
    dt_s: float = 0.1
    horizon_s: float = 5.0
    seed: int = 20261216
    max_sensor_noise_m: float = 5.0

    def __post_init__(self) -> None:
        if self.dt_s <= 0 or self.horizon_s <= 0 or self.max_sensor_noise_m < 0:
            raise ValueError("invalid twin configuration")


@dataclass(frozen=True)
class TwinFrame:
    time_s: float
    true_positions_xy_m: np.ndarray
    observed_positions_xy_m: np.ndarray
    observed_velocities_xy_mps: np.ndarray
    covariance_xy_m2: np.ndarray
    sensor_quality: float
    track_confidence: float
    sensor_disagreement: float
    fault: FaultType
    actuator_command: None = None


class HILAdapter(Protocol):
    def inject(self, frame: TwinFrame) -> None: ...
    def read(self) -> TwinFrame: ...


class ReplayHIL:
    """Deterministischer HIL-Ersatz mit FIFO-Replay, ohne Aktuatorausgang."""

    def __init__(self) -> None:
        self._queue: list[TwinFrame] = []

    def inject(self, frame: TwinFrame) -> None:
        if frame.actuator_command is not None:
            raise ValueError("HIL adapter rejects actuator commands")
        self._queue.append(frame)

    def read(self) -> TwinFrame:
        if not self._queue:
            raise RuntimeError("HIL queue empty")
        return self._queue.pop(0)


class DigitalTwin:
    def __init__(self, config: TwinConfig = TwinConfig()) -> None:
        self.config = config

    def replay(
        self,
        positions_xy_m: np.ndarray,
        velocities_xy_mps: np.ndarray,
        *,
        fault: FaultType = FaultType.NONE,
        fault_time_s: float | None = None,
        acceleration_xy_mps2: np.ndarray | None = None,
    ) -> list[TwinFrame]:
        positions = np.asarray(positions_xy_m, dtype=float)
        velocities = np.asarray(velocities_xy_mps, dtype=float)
        if positions.ndim != 2 or positions.shape[1] != 2 or velocities.shape != positions.shape:
            raise ValueError("positions and velocities must have shape (N,2)")
        if not np.all(np.isfinite(positions)) or not np.all(np.isfinite(velocities)):
            raise ValueError("non-finite initial state")
        acceleration = np.zeros_like(positions) if acceleration_xy_mps2 is None else np.asarray(acceleration_xy_mps2, dtype=float)
        if acceleration.shape != positions.shape or not np.all(np.isfinite(acceleration)):
            raise ValueError("invalid acceleration")
        rng = np.random.default_rng(self.config.seed)
        true_position = positions.copy()
        current_velocity = velocities.copy()
        frames: list[TwinFrame] = []
        steps = int(np.floor(self.config.horizon_s / self.config.dt_s + 1e-9)) + 1
        for step in range(steps):
            now = round(step * self.config.dt_s, 9)
            active = fault if fault_time_s is None or now >= fault_time_s else FaultType.NONE
            noise = rng.normal(0.0, self.config.max_sensor_noise_m, size=positions.shape)
            observed = true_position + noise
            quality = 0.98
            confidence = 0.96
            disagreement = 0.03
            covariance_scale = self.config.max_sensor_noise_m ** 2
            if active == FaultType.SENSOR_DEGRADATION:
                quality, confidence, disagreement = 0.55, 0.55, 0.45
                covariance_scale *= 9.0
            elif active == FaultType.GNSS_JUMP:
                observed = observed + np.array([100.0, -100.0])
                quality, confidence, disagreement = 0.4, 0.35, 0.8
                covariance_scale *= 16.0
            elif active == FaultType.C2_LOSS:
                quality, confidence, disagreement = 0.0, 0.0, 1.0
            elif active == FaultType.BATTERY_RESERVE:
                quality, confidence, disagreement = 0.75, 0.7, 0.25
            elif active == FaultType.WEATHER_DEGRADATION:
                quality, confidence, disagreement = 0.65, 0.65, 0.35
                covariance_scale *= 4.0
            covariance = np.tile(np.eye(2) * covariance_scale, (len(positions), 1, 1))
            frames.append(TwinFrame(now, true_position.copy(), observed, current_velocity.copy(), covariance, quality, confidence, disagreement, active))
            true_position = true_position + current_velocity * self.config.dt_s + 0.5 * acceleration * self.config.dt_s ** 2
            current_velocity = current_velocity + acceleration * self.config.dt_s
        return frames


def monte_carlo_reachability(
    positions: np.ndarray,
    velocities: np.ndarray,
    covariances: np.ndarray,
    times: np.ndarray,
    max_acceleration: np.ndarray,
    *,
    samples: int = 100,
    seed: int = 20261216,
) -> dict[str, Any]:
    """Run seeded uncertainty perturbations and report conservative radius bands."""
    if samples <= 0:
        raise ValueError("samples must be positive")
    base_cov = np.asarray(covariances, dtype=float)
    if base_cov.ndim != 3 or base_cov.shape[1:] != (2, 2):
        raise ValueError("covariances must have shape (N,2,2)")
    rng = np.random.default_rng(seed)
    radius_runs = []
    for _ in range(samples):
        scale = rng.uniform(0.9, 1.25, size=(len(base_cov), 1, 1))
        perturbed = base_cov * scale
        _, radii = batch_reachability(positions, velocities, perturbed, times, max_acceleration)
        radius_runs.append(radii)
    stack = np.asarray(radius_runs)
    return {
        "samples": samples,
        "seed": seed,
        "radius_min_m": stack.min(axis=0),
        "radius_mean_m": stack.mean(axis=0),
        "radius_max_m": stack.max(axis=0),
        "all_finite": bool(np.all(np.isfinite(stack))),
    }


def benchmark_callable(callable_: Callable[[], Any], *, repetitions: int = 20) -> dict[str, float]:
    """Measure local processing latency; no claim about real-time certification."""
    if repetitions <= 0:
        raise ValueError("repetitions must be positive")
    durations_ms = []
    for _ in range(repetitions):
        start = time.perf_counter_ns()
        callable_()
        durations_ms.append((time.perf_counter_ns() - start) / 1_000_000.0)
    values = np.asarray(durations_ms)
    return {
        "repetitions": float(repetitions),
        "min_ms": float(values.min()),
        "mean_ms": float(values.mean()),
        "p95_ms": float(np.percentile(values, 95)),
        "p99_ms": float(np.percentile(values, 99)),
        "max_ms": float(values.max()),
    }


def independent_safety_review(results: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Review recorded decisions independently of the scenario generator."""
    findings: list[str] = []
    count = 0
    for result in results:
        count += 1
        if result.get("actuator_command") is not None:
            findings.append("ACTUATOR_COMMAND_PRESENT")
        if result.get("state") == "PASS" and result.get("human_review_required"):
            findings.append("PASS_WITH_HUMAN_REVIEW_FLAG")
        if result.get("state") not in {"PASS", "REVIEW", "MODEL_INVALID", "COLLISION_POSSIBLE", "FAIL_CLOSED"}:
            findings.append("UNKNOWN_STATE")
    return {
        "records_reviewed": count,
        "status": "PASS" if not findings else "FAIL",
        "findings": sorted(set(findings)),
        "independent_of_llm": True,
    }
