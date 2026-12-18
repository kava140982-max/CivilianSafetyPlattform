#!/usr/bin/env python3
"""Emit a civilian-safety/1.0 trace from a canonical scenario input.

This is the D2 Python adapter. It maps the existing passive Python benchmark
onto the shared trace shape. It does not claim semantic or numerical parity
with Julia; solver_status is therefore NOT_APPLICABLE.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from safety_benchmark import (  # noqa: E402
    AgentStatus,
    AerialObject,
    Agent,
    CrowdZone,
    NoFlyZone,
    Vec3,
    World,
    CommsModel,
    average_consensus,
    crowd_risk,
    evaluate_safety,
    observation_goals,
    predicted_risk,
    safety_gate,
    step_agents,
    step_object,
)
from scripts.trace_contract import (  # noqa: E402
    normalize_trace,
    write_canonical_trace,
)


SCENARIO_REQUIRED = (
    "scenario_id", "seed", "initial_state", "communication", "time",
    "failure_events", "expected_safety_rules",
)
VECTOR_FIELDS = ("x", "y", "z")
STATUSES = {"active", "failed", "emergency_brake"}
FAILURE_KINDS = {"agent_failure"}
SEVERITIES = {"low", "medium", "high", "critical"}


def _finite(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise ValueError(f"{field} must be a finite number")
    return float(value)


def _vector(value: Any, field: str) -> Vec3:
    if not isinstance(value, Mapping) or any(name not in value for name in VECTOR_FIELDS):
        raise ValueError(f"{field} must contain x, y and z")
    return Vec3(*(_finite(value[name], f"{field}.{name}") for name in VECTOR_FIELDS))


def _require(value: Any, field: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} must be an object")
    return value


def validate_scenario(scenario: Mapping[str, Any]) -> list[str]:
    """Return errors for a canonical scenario; callers must fail closed on any error."""
    errors: list[str] = []
    try:
        missing = [name for name in SCENARIO_REQUIRED if name not in scenario]
        if missing:
            raise ValueError(f"scenario missing required fields: {', '.join(missing)}")
        if not isinstance(scenario["scenario_id"], str) or not scenario["scenario_id"]:
            raise ValueError("scenario_id must be a non-empty string")
        if isinstance(scenario["seed"], bool) or not isinstance(scenario["seed"], int):
            raise ValueError("seed must be an integer")

        initial = _require(scenario["initial_state"], "initial_state")
        for field in ("agents", "object", "crowd_zones", "no_fly_zones"):
            if field not in initial:
                raise ValueError(f"initial_state missing {field}")
        agents = initial["agents"]
        if not isinstance(agents, list) or not agents:
            raise ValueError("initial_state.agents must be a non-empty list")
        ids: list[int] = []
        for index, item in enumerate(agents):
            agent = _require(item, f"initial_state.agents[{index}]")
            for field in ("agent_id", "position", "velocity", "status"):
                if field not in agent:
                    raise ValueError(f"initial_state.agents[{index}] missing {field}")
            agent_id = agent["agent_id"]
            if isinstance(agent_id, bool) or not isinstance(agent_id, int) or agent_id < 1:
                raise ValueError(f"initial_state.agents[{index}].agent_id must be positive integer")
            ids.append(agent_id)
            _vector(agent["position"], f"initial_state.agents[{index}].position")
            _vector(agent["velocity"], f"initial_state.agents[{index}].velocity")
            if agent["status"] not in STATUSES:
                raise ValueError(f"initial_state.agents[{index}].status is unsupported")
        if ids != sorted(set(ids)):
            raise ValueError("initial_state.agents must have unique ascending agent_id values")

        obj = _require(initial["object"], "initial_state.object")
        for field in ("position", "velocity", "radius", "monitored"):
            if field not in obj:
                raise ValueError(f"initial_state.object missing {field}")
        _vector(obj["position"], "initial_state.object.position")
        _vector(obj["velocity"], "initial_state.object.velocity")
        if _finite(obj["radius"], "initial_state.object.radius") <= 0 or not isinstance(obj["monitored"], bool):
            raise ValueError("initial_state.object has invalid radius or monitored flag")

        for zone_type in ("crowd_zones", "no_fly_zones"):
            zones = initial[zone_type]
            if not isinstance(zones, list) or not zones:
                raise ValueError(f"initial_state.{zone_type} must be a non-empty list")
            for index, item in enumerate(zones):
                zone = _require(item, f"initial_state.{zone_type}[{index}]")
                for field in ("center", "radius"):
                    if field not in zone:
                        raise ValueError(f"initial_state.{zone_type}[{index}] missing {field}")
                _vector(zone["center"], f"initial_state.{zone_type}[{index}].center")
                if _finite(zone["radius"], f"initial_state.{zone_type}[{index}].radius") <= 0:
                    raise ValueError(f"initial_state.{zone_type}[{index}].radius must be positive")
                if zone_type == "crowd_zones":
                    density = _finite(zone.get("density", 1.0), f"initial_state.crowd_zones[{index}].density")
                    if not 0 <= density <= 1:
                        raise ValueError("crowd density must be within [0, 1]")
                else:
                    low = _finite(zone.get("altitude_min", 0.0), f"initial_state.no_fly_zones[{index}].altitude_min")
                    high = _finite(zone.get("altitude_max", 0.0), f"initial_state.no_fly_zones[{index}].altitude_max")
                    if low > high:
                        raise ValueError("no-fly altitude_min must not exceed altitude_max")

        communication = _require(scenario["communication"], "communication")
        for field in ("packet_loss", "latency_min_s", "latency_max_s", "communication_range_m"):
            if field not in communication:
                raise ValueError(f"communication missing {field}")
        packet_loss = _finite(communication["packet_loss"], "communication.packet_loss")
        latency_min = _finite(communication["latency_min_s"], "communication.latency_min_s")
        latency_max = _finite(communication["latency_max_s"], "communication.latency_max_s")
        if not 0 <= packet_loss < 1 or not 0 <= latency_min <= latency_max or _finite(communication["communication_range_m"], "communication.communication_range_m") <= 0:
            raise ValueError("communication bounds are invalid")

        time = _require(scenario["time"], "time")
        for field in ("start_s", "dt_s", "horizon_s"):
            if field not in time:
                raise ValueError(f"time missing {field}")
        start = _finite(time["start_s"], "time.start_s")
        dt = _finite(time["dt_s"], "time.dt_s")
        horizon = _finite(time["horizon_s"], "time.horizon_s")
        if start < 0 or dt <= 0 or horizon <= start:
            raise ValueError("time bounds are invalid")

        events = scenario["failure_events"]
        if not isinstance(events, list):
            raise ValueError("failure_events must be a list")
        previous_time = start
        for index, item in enumerate(events):
            event = _require(item, f"failure_events[{index}]")
            for field in ("time_s", "agent_id", "kind"):
                if field not in event:
                    raise ValueError(f"failure_events[{index}] missing {field}")
            event_time = _finite(event["time_s"], f"failure_events[{index}].time_s")
            if not start <= event_time <= horizon or event_time < previous_time:
                raise ValueError("failure_events must be ordered and within the time range")
            if event["agent_id"] not in ids or event["kind"] not in FAILURE_KINDS:
                raise ValueError(f"failure_events[{index}] references an invalid agent or kind")
            previous_time = event_time

        rules = scenario["expected_safety_rules"]
        if not isinstance(rules, list) or not rules:
            raise ValueError("expected_safety_rules must be a non-empty list")
        for index, item in enumerate(rules):
            rule = _require(item, f"expected_safety_rules[{index}]")
            for field in ("rule_id", "description", "severity"):
                if field not in rule:
                    raise ValueError(f"expected_safety_rules[{index}] missing {field}")
            if not rule["rule_id"] or not rule["description"] or rule["severity"] not in SEVERITIES:
                raise ValueError(f"expected_safety_rules[{index}] has invalid values")
    except (TypeError, ValueError) as error:
        errors.append(str(error))
    return errors


def load_scenario(path: Path) -> dict[str, Any]:
    scenario = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_scenario(scenario)
    if errors:
        raise ValueError("invalid canonical scenario: " + "; ".join(errors))
    return scenario


def _vec(value: Mapping[str, Any]) -> Vec3:
    return _vector(value, "vector")


def _world_from_scenario(scenario: Mapping[str, Any]) -> World:
    initial = scenario["initial_state"]
    agents = [
        Agent(
            item["agent_id"],
            _vec(item["position"]),
            _vec(item["velocity"]),
            AgentStatus(item["status"]),
        )
        for item in initial["agents"]
    ]
    obj = initial["object"]
    aerial_object = AerialObject(_vec(obj["position"]), _vec(obj["velocity"]), obj["radius"], obj["monitored"])
    crowd = initial["crowd_zones"][0]
    crowd_zone = CrowdZone(_vec(crowd["center"]), crowd["radius"], crowd.get("density", 1.0))
    no_fly = [
        NoFlyZone(_vec(zone["center"]), zone["radius"], zone.get("altitude_min", 0.0), zone.get("altitude_max", 0.0))
        for zone in initial["no_fly_zones"]
    ]
    time = scenario["time"]
    return World(time["start_s"], time["dt_s"], agents, aerial_object, crowd_zone, no_fly)


def run_trace(scenario: Mapping[str, Any]) -> dict[str, Any]:
    errors = validate_scenario(scenario)
    if errors:
        raise ValueError("invalid canonical scenario: " + "; ".join(errors))
    world = _world_from_scenario(scenario)
    communication = scenario["communication"]
    comms = CommsModel(
        communication["packet_loss"],
        communication["latency_min_s"],
        communication["latency_max_s"],
        scenario["seed"],
        deterministic_trace=True,
    )
    horizon = scenario["time"]["horizon_s"]
    minimum_separation = float(scenario.get("parameters", {}).get("minimum_agent_separation_m", 18.0))
    safe_distance = float(scenario.get("parameters", {}).get("safe_distance_m", 35.0))
    events = list(scenario["failure_events"])
    event_index = 0
    steps: list[dict[str, Any]] = []
    sent_total = delivered_total = dropped_total = 0
    blocks_total = brakes_total = 0
    step_number = 0
    while world.time < horizon - 1e-9:
        comms.set_round(step_number)
        while event_index < len(events) and events[event_index]["time_s"] <= world.time + 1e-9:
            event = events[event_index]
            target = next(agent for agent in world.agents if agent.agent_id == event["agent_id"])
            target.status = AgentStatus.FAILED
            target.failure_time = world.time
            event_index += 1
        active = [agent for agent in world.agents if agent.status != AgentStatus.FAILED]
        attempted = len(active) * max(len(active) - 1, 0)
        queue_before = len(comms.queue)
        for agent in active:
            comms.enqueue_observation(world, agent.agent_id)
        enqueued = len(comms.queue) - queue_before
        dropped_total += attempted - enqueued
        sent_total += attempted
        delivered = comms.deliver(world.time)
        delivered_total += len(delivered)
        average_consensus(world, delivered)
        goals = observation_goals(world, safe_distance=safe_distance)
        allowed, _reason = safety_gate(world, goals, minimum_separation=minimum_separation)
        step_blocks = 0
        if not allowed:
            step_blocks += 1
            goals = {agent.agent_id: agent.position for agent in active}
        before_status = {agent.agent_id: agent.status for agent in world.agents}
        step_agents(world, goals)
        step_object(world)
        state, risk = evaluate_safety(world, minimum_separation=minimum_separation)
        if state == "blocked":
            step_blocks += 1
        step_brakes = sum(
            before_status[agent.agent_id] != AgentStatus.EMERGENCY_BRAKE
            and agent.status == AgentStatus.EMERGENCY_BRAKE
            for agent in world.agents
        )
        blocks_total += step_blocks
        brakes_total += step_brakes
        active_ids = sorted(agent.agent_id for agent in world.agents if agent.status != AgentStatus.FAILED)
        failed_ids = sorted(agent.agent_id for agent in world.agents if agent.status == AgentStatus.FAILED)
        coordination_risk = min(1.0, sum(
            agent.position.distance(goals.get(agent.agent_id, agent.position))
            for agent in world.agents if agent.status != AgentStatus.FAILED
        ) / max(1, len(active_ids)) / 50.0)
        steps.append({
            "step": step_number,
            "time_s": world.time,
            "status": "RUNNING",
            "active_agents": active_ids,
            "failed_agents": failed_ids,
            "safety_blocks": blocks_total,
            "emergency_brakes": brakes_total,
            "candidate_count": len(goals),
            "solver_status": "NOT_APPLICABLE",
            "risk_values": {
                "civilian_risk": risk,
                "coordination_risk": coordination_risk,
                "aggregate_risk": max(risk, coordination_risk),
            },
            "communication_counters": {
                "sent": sent_total,
                "delivered": delivered_total,
                "dropped": dropped_total,
                "pending": len(comms.queue),
            },
        })
        world.time += world.dt
        step_number += 1
    if steps:
        steps[-1]["status"] = "PASS" if steps[-1]["risk_values"]["aggregate_risk"] <= 0.25 else "REVIEW"
    return normalize_trace({
        "schema": "civilian-safety-trace/1.0",
        "scenario_id": scenario["scenario_id"],
        "seed": scenario["seed"],
        "engine": "python",
        "steps": steps,
    })


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    trace = run_trace(load_scenario(args.scenario))
    write_canonical_trace(trace, args.output)
    print(json.dumps({"schema": trace["schema"], "steps": len(trace["steps"]), "output": str(args.output)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
