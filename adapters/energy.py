from __future__ import annotations
from typing import Any
from .common import expected, injection, outcome

class EnergyAdapter:
    adapter_id = "energy-reference"
    def build_scenario(self, seed: int) -> dict[str, Any]:
        return {"schema":"universal-scenario/1.0","scenario_id":"energy-grid-reference","domain":"energy","version":"1.0.0","seed":seed,"agents":[{"agent_id":"grid-controller","type":"distributed-controller","initial_state":{"frequency_hz":50.0,"voltage_pu":1.0}},{"agent_id":"storage-node","type":"storage-node","initial_state":{"charge_pu":0.7}},{"agent_id":"substation-a","type":"substation","initial_state":{"breaker":"closed"}}],"environment":{"topology":"radial-microgrid","nominal_frequency_hz":50.0,"state_consistency":"eventual"},"timeline":{"start_s":0.0,"step_s":0.5,"horizon_s":10.0},"constraints":[{"constraint_id":"frequency-band","kind":"bounded-state","parameters":{"min_hz":49.0,"max_hz":51.0}}],"fault_model":{"injections":[injection("grid-packet-loss","packet-loss",{"loss_ratio":0.35},seed,"communication degradation"),injection("grid-partition","partition",{"duration_s":2.0},seed,"temporary network partition")]},"invariants":[expected("frequency-stability","Grid frequency remains within declared operating band.","critical"),expected("safe-islanding","Partition does not create an unsafe control command.","critical")],"expected_outcomes":[outcome("bounded-state","Distributed state remains bounded under communication loss.")]}
