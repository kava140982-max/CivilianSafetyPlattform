#!/usr/bin/env python3
"""Domain-neutral execution boundary for Universal Scenario Contract adapters."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Protocol
from universal_scenario import normalize_scenario, scenario_sha256

class ScenarioAdapter(Protocol):
    adapter_id: str
    def build_scenario(self, seed: int) -> dict[str, Any]: ...

@dataclass(frozen=True)
class AssuranceRun:
    adapter_id: str
    scenario_id: str
    domain: str
    scenario_sha256: str
    agent_count: int
    injection_count: int
    invariant_count: int
    contract_schema: str


def evaluate_adapter(adapter: ScenarioAdapter, *, seed: int) -> AssuranceRun:
    """Validate any adapter through the same path; no domain-specific branches."""
    raw = adapter.build_scenario(seed)
    normalized = normalize_scenario(raw)
    return AssuranceRun(
        adapter_id=adapter.adapter_id,
        scenario_id=normalized["scenario_id"],
        domain=normalized["domain"],
        scenario_sha256=scenario_sha256(normalized),
        agent_count=len(normalized["agents"]),
        injection_count=len(normalized["fault_model"]["injections"]),
        invariant_count=len(normalized["invariants"]),
        contract_schema=normalized["schema"],
    )


def evaluate_adapters(adapters: list[ScenarioAdapter], *, seed: int) -> list[AssuranceRun]:
    if not adapters:
        raise ValueError("at least one adapter is required")
    return [evaluate_adapter(adapter, seed=seed) for adapter in adapters]
