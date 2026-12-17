#!/usr/bin/env python3
"""Reproduzierbarer Offline-Orchestrator für die Phase-1-Safety-Baseline."""
from __future__ import annotations

from typing import Any, Optional

from phase1_runtime import AuditChain, RuntimeFrame, RuntimeMonitor, combine_runtime_with_decision
from production_pipeline import DynamicsBounds, SafetyDecision, run_pipeline


class MonitoredSafetyPipeline:
    """Führt Runtime-Gate, deterministische Engine und Audit in fester Reihenfolge aus."""

    def __init__(self, runtime_monitor: RuntimeMonitor, *, audit: Optional[AuditChain] = None) -> None:
        self.runtime_monitor = runtime_monitor
        self.audit = audit or AuditChain()

    def run_frame(
        self,
        *,
        frame: RuntimeFrame,
        now_monotonic_s: float,
        positions: Any,
        velocities: Any,
        covariances: Any,
        previous_velocities: Any,
        times: Any,
        bounds: DynamicsBounds,
        dt_s: float,
        z3_timeout_ms: int = 100,
    ) -> dict[str, Any]:
        runtime = self.runtime_monitor.assess(frame, now_monotonic_s=now_monotonic_s)
        self.audit.append("runtime_assessment", {
            "frame_id": frame.frame_id,
            "state": runtime.state.value,
            "reasons": list(runtime.reasons),
            "human_review_required": runtime.human_review_required,
        })
        if runtime.state.value != "HEALTHY":
            state, review, reasons = combine_runtime_with_decision(runtime, "PASS")
            result = {
                "state": state,
                "human_review_required": review,
                "reasons": list(reasons),
                "actuator_command": None,
                "pipeline_decision": None,
            }
            self.audit.append("decision", {key: value for key, value in result.items() if key != "pipeline_decision"})
            return result

        decision: SafetyDecision = run_pipeline(
            positions, velocities, covariances, previous_velocities,
            times, bounds, dt_s, z3_timeout_ms=z3_timeout_ms,
        )
        state, review, runtime_reasons = combine_runtime_with_decision(runtime, decision.state.value)
        result = {
            "state": state,
            "human_review_required": review or decision.human_review_required,
            "reasons": list(decision.reasons) + list(runtime_reasons),
            "actuator_command": None,
            "pipeline_decision": decision.to_json(),
        }
        self.audit.append("decision", {key: value for key, value in result.items() if key != "pipeline_decision"})
        return result
