#!/usr/bin/env python3
"""Familienfreundlicher Safety-Monitoring-Benchmark.

Bewusst nichtmilitärisch: Das Flugobjekt wird nur beobachtet. Es gibt keine
Abfang-, Kollisions-, Abschuss- oder Zwangssteuerungslogik.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
import json
import math
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float

    def __add__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> "Vec3":
        return Vec3(self.x * scalar, self.y * scalar, self.z * scalar)

    def norm(self) -> float:
        return math.sqrt(self.x**2 + self.y**2 + self.z**2)

    def distance(self, other: "Vec3") -> float:
        return (self - other).norm()


class AgentStatus(str, Enum):
    ACTIVE = "active"
    FAILED = "failed"
    EMERGENCY_BRAKE = "emergency_brake"


@dataclass
class Agent:
    agent_id: int
    position: Vec3
    velocity: Vec3 = field(default_factory=lambda: Vec3(0, 0, 0))
    status: AgentStatus = AgentStatus.ACTIVE
    last_consensus: Vec3 = field(default_factory=lambda: Vec3(0, 0, 0))
    failure_time: Optional[float] = None


@dataclass
class AerialObject:
    position: Vec3
    velocity: Vec3
    radius: float = 2.0
    monitored: bool = False


@dataclass(frozen=True)
class CrowdZone:
    center: Vec3
    radius: float
    density: float


@dataclass(frozen=True)
class NoFlyZone:
    center: Vec3
    radius: float
    altitude_min: float
    altitude_max: float


@dataclass
class Message:
    sender: int
    receiver: int
    sent_at: float
    deliver_at: float
    kind: str
    payload: Vec3


@dataclass
class World:
    time: float
    dt: float
    agents: List[Agent]
    aerial_object: AerialObject
    crowd: CrowdZone
    no_fly: List[NoFlyZone]
    warnings_issued: int = 0


@dataclass
class Metrics:
    mission_success: bool
    civilian_risk_score: float
    coordination_stability: float
    resilience_score: float
    time_to_safe_state: float
    emergency_brakes: int
    safety_blocks: int


class CommsModel:
    def __init__(self, packet_loss: float, latency_min: float, latency_max: float, seed: int,
                 deterministic_trace: bool = False):
        self.packet_loss = packet_loss
        self.latency_min = latency_min
        self.latency_max = latency_max
        self.queue: List[Message] = []
        self.rng = random.Random(seed)
        self.seed = seed
        self.deterministic_trace = deterministic_trace
        self.round_index = 0

    def set_round(self, round_index: int) -> None:
        self.round_index = round_index

    def _trace_uniform(self, sender: int, receiver: int, draw: int) -> float:
        """Return the shared Python/Julia trace PRNG value in [0, 1)."""
        mask = (1 << 64) - 1
        value = self.seed & mask
        for component in (self.round_index, sender, receiver, draw):
            value = (value ^ ((component & mask) * 0x9E3779B97F4A7C15)) & mask
            value = (value + 0x9E3779B97F4A7C15) & mask
            value = ((value ^ (value >> 30)) * 0xBF58476D1CE4E5B9) & mask
            value = ((value ^ (value >> 27)) * 0x94D049BB133111EB) & mask
            value ^= value >> 31
        return (value & mask) / float(1 << 64)

    def enqueue_observation(self, world: World, sender: int) -> None:
        for receiver in self.active_ids(world):
            if receiver == sender:
                continue
            loss_draw = (self._trace_uniform(sender, receiver, 0)
                         if self.deterministic_trace else self.rng.random())
            if loss_draw < self.packet_loss:
                continue
            latency_draw = (self._trace_uniform(sender, receiver, 1)
                            if self.deterministic_trace else self.rng.random())
            latency = self.latency_min + latency_draw * (self.latency_max - self.latency_min)
            self.queue.append(Message(sender, receiver, world.time,
                                      world.time + latency, "observation",
                                      world.aerial_object.position))

    def deliver(self, now: float) -> List[Message]:
        ready = [m for m in self.queue if m.deliver_at <= now]
        self.queue = [m for m in self.queue if m.deliver_at > now]
        return ready

    @staticmethod
    def active_ids(world: World) -> List[int]:
        return [a.agent_id for a in world.agents if a.status != AgentStatus.FAILED]


def inside(point: Vec3, center: Vec3, radius: float) -> bool:
    return point.distance(center) <= radius


def crowd_risk(point: Vec3, crowd: CrowdZone) -> float:
    distance = point.distance(crowd.center)
    if distance >= crowd.radius:
        return 0.0
    return max(0.0, min(1.0, crowd.density * (1.0 - distance / crowd.radius)))


def predicted_risk(obj: AerialObject, crowd: CrowdZone, horizon: float) -> float:
    future = obj.position + obj.velocity * horizon
    return max(0.0, min(1.0, crowd_risk(future, crowd) * min(1.0, horizon / 5.0)))


def step_object(world: World) -> None:
    world.aerial_object.position = world.aerial_object.position + world.aerial_object.velocity * world.dt


def step_agents(world: World, goals: Dict[int, Vec3]) -> None:
    for agent in world.agents:
        if agent.status == AgentStatus.FAILED:
            continue
        goal = goals.get(agent.agent_id, agent.position)
        direction = goal - agent.position
        distance = direction.norm()
        if distance < 0.2:
            agent.velocity = Vec3(0, 0, 0)
        else:
            step = min(12.0 * world.dt, distance)
            agent.velocity = direction * (step / distance / world.dt)
            agent.position = agent.position + direction * (step / distance)
        if any(inside(agent.position, zone.center, zone.radius)
               and zone.altitude_min <= agent.position.z <= zone.altitude_max
               for zone in world.no_fly):
            agent.status = AgentStatus.EMERGENCY_BRAKE
            agent.velocity = Vec3(0, 0, 0)


def average_consensus(world: World, messages: List[Message]) -> None:
    samples: Dict[int, List[Vec3]] = {
        a.agent_id: [a.last_consensus]
        for a in world.agents if a.status != AgentStatus.FAILED
    }
    for message in messages:
        if message.receiver in samples:
            samples[message.receiver].append(message.payload)
    for agent in world.agents:
        if agent.status == AgentStatus.FAILED or not samples.get(agent.agent_id):
            continue
        values = samples[agent.agent_id]
        agent.last_consensus = Vec3(
            sum(v.x for v in values) / len(values),
            sum(v.y for v in values) / len(values),
            sum(v.z for v in values) / len(values),
        )


def observation_goals(world: World, safe_distance: float) -> Dict[int, Vec3]:
    active = [a for a in world.agents if a.status != AgentStatus.FAILED]
    count = max(1, len(active))
    center = world.aerial_object.position
    goals: Dict[int, Vec3] = {}
    for index, agent in enumerate(active):
        angle = 2.0 * math.pi * index / count
        goals[agent.agent_id] = Vec3(
            center.x + safe_distance * math.cos(angle),
            center.y + safe_distance * math.sin(angle),
            max(20.0, center.z + 8.0),
        )
    return goals


def safety_gate(world: World, goals: Dict[int, Vec3], minimum_separation: float) -> Tuple[bool, str]:
    for point in goals.values():
        if crowd_risk(point, world.crowd) > 0.05:
            return False, "crowd_risk"
        if any(inside(point, zone.center, zone.radius) for zone in world.no_fly):
            return False, "no_fly_zone"
    active = [a for a in world.agents if a.status != AgentStatus.FAILED]
    for index, first in enumerate(active):
        for second in active[index + 1:]:
            p1 = goals.get(first.agent_id, first.position)
            p2 = goals.get(second.agent_id, second.position)
            if p1.distance(p2) < minimum_separation:
                return False, "separation"
    if predicted_risk(world.aerial_object, world.crowd, 3.0) > 0.25:
        return False, "predicted_object_risk"
    return True, "ok"


def evaluate_safety(world: World, minimum_separation: float) -> Tuple[str, float]:
    risk = max(
        predicted_risk(world.aerial_object, world.crowd, 3.0),
        max((crowd_risk(a.position, world.crowd)
             for a in world.agents if a.status != AgentStatus.FAILED), default=0.0),
    )
    active = [a for a in world.agents if a.status != AgentStatus.FAILED]
    close_pair = any(
        first.position.distance(second.position) < minimum_separation
        for index, first in enumerate(active)
        for second in active[index + 1:]
    )
    if close_pair:
        for index, first in enumerate(active):
            for second in active[index + 1:]:
                if first.position.distance(second.position) < minimum_separation:
                    first.status = AgentStatus.EMERGENCY_BRAKE
                    second.status = AgentStatus.EMERGENCY_BRAKE
        return "emergency_brake", risk
    return ("blocked", risk) if risk > 0.25 else ("clear", risk)


def build_world() -> World:
    agents = [Agent(i, Vec3(-80.0 + 30.0 * i, -70.0, 35.0)) for i in range(1, 6)]
    # 180 km/h = 50 m/s. Das Objekt wird ausschließlich beobachtet.
    aerial_object = AerialObject(Vec3(-220.0, 0.0, 60.0), Vec3(50.0, 0.0, 0.0))
    crowd = CrowdZone(Vec3(0.0, 0.0, 0.0), 90.0, 1.0)
    no_fly = [NoFlyZone(Vec3(0.0, 0.0, 0.0), 105.0, 0.0, 120.0)]
    return World(0.0, 0.1, agents, aerial_object, crowd, no_fly)


def run_benchmark(duration: float = 20.0, seed: int = 7, failure_time: float = 8.0) -> Metrics:
    world = build_world()
    comms = CommsModel(0.20, 0.01, 0.20, seed)
    risk_sum = 0.0
    stability_sum = 0.0
    blocks = 0
    brakes = 0
    failed = False
    steps = 0

    while world.time < duration - 1e-9:
        if not failed and world.time >= failure_time:
            world.agents[-1].status = AgentStatus.FAILED
            world.agents[-1].failure_time = world.time
            failed = True
        for agent in world.agents:
            if agent.status != AgentStatus.FAILED:
                comms.enqueue_observation(world, agent.agent_id)
        average_consensus(world, comms.deliver(world.time))
        goals = observation_goals(world, safe_distance=35.0)
        allowed, _reason = safety_gate(world, goals, minimum_separation=18.0)
        if not allowed:
            blocks += 1
            goals = {a.agent_id: a.position for a in world.agents
                     if a.status != AgentStatus.FAILED}
        step_agents(world, goals)
        step_object(world)
        state, risk = evaluate_safety(world, minimum_separation=18.0)
        if state == "blocked":
            blocks += 1
        elif state == "emergency_brake":
            brakes += 1
        risk_sum += risk
        errors = [a.position.distance(goals.get(a.agent_id, a.position))
                  for a in world.agents if a.status != AgentStatus.FAILED]
        stability_sum += min(1.0, sum(errors) / max(1, len(errors)) / 50.0)
        world.warnings_issued += int(risk > 0.15)
        world.time += world.dt
        steps += 1

    final_risk = max(0.0, min(1.0, risk_sum / max(1, steps)))
    success = predicted_risk(world.aerial_object, world.crowd, 3.0) <= 0.25
    active_fraction = sum(a.status != AgentStatus.FAILED for a in world.agents) / len(world.agents)
    # Sicherheitsblockierungen sind kein Resilienzfehler: Sie zeigen, dass ein
    # riskanter Vorschlag korrekt zurückgewiesen wurde. Resilienz misst hier
    # nur, wie viel Beobachtungskapazität nach dem Agentenausfall verbleibt
    # und ob dadurch Notbremsungen nötig wurden.
    resilience = (active_fraction * (1.0 - brakes / max(1, steps))) if failed else 1.0
    return Metrics(
        mission_success=bool(success),
        civilian_risk_score=final_risk,
        coordination_stability=max(0.0, min(1.0, stability_sum / max(1, steps))),
        resilience_score=max(0.0, min(1.0, resilience)),
        time_to_safe_state=duration,
        emergency_brakes=brakes,
        safety_blocks=blocks,
    )


def main() -> None:
    output = Path(__file__).with_name("report.json")
    metrics = run_benchmark()
    output.write_text(json.dumps(asdict(metrics), indent=2) + "\n", encoding="utf-8")
    print(f"Bericht geschrieben: {output}")
    print(json.dumps(asdict(metrics), indent=2))


if __name__ == "__main__":
    main()
