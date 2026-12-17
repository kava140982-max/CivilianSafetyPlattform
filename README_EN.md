# Civilian Family Safety Monitoring Platform

[![validation](https://github.com/kava140982-max/CivilianSafetyPlattform/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kava140982-max/CivilianSafetyPlattform/actions/workflows/ci.yml)

## What this project is

This repository contains a civilian, passive multi-agent simulation platform. It studies how autonomous observation agents coordinate when communication is delayed or lost, agents fail, observations conflict, and protected civilian zones change over time.

The project is a research benchmark and software prototype. It provides controlled, reproducible simulations for comparing coordination strategies. It is not a certified aviation, surveillance, emergency-response, or safety system.

![Apophis-Systems visual identity](assets/MonochromeVisitenkartenaufSchiefer.png)

## What the platform simulates

The simulation contains a passive aerial object, observation agents, a civilian zone, minimum separation distances, communication links, no-fly areas, safety gates, and scenario-specific disturbances. Agents produce observation and coordination data. They do not control the observed object.

The implementation includes configurable agent counts, time steps, simulation durations, random seeds, bounded local information, Average Consensus, Weighted Consensus, Distributed Consensus, packet loss, variable latency, network partitions, agent failures, conflicting observations, dynamic civilian zones, safety blocks, emergency-brake decisions, raw JSON results, and multi-seed aggregates.

The safety layer is fail-closed. A proposed observation position is blocked when it cannot pass the configured safety checks. The observed object remains passive throughout the simulation.

## What the platform is not

This project is not drone-control software and not autonomous operational software. It contains no weapon, launch, capture, interception, collision, coercive steering, or physical-interception functionality.

It is not an aviation-certified or civilian-protection product. It does not replace hazard analysis, aviation approval, Remote ID or geofencing infrastructure, human authorization, privacy review, certified fail-safe landing, or operational testing.

Terms such as “safety”, “emergency brake”, and “civilian zone” refer to internal simulation logic. They are not claims of real-world safety performance.

## Implemented strategies

### Average Consensus

Average Consensus uses the center of the active local estimates. It is the reference strategy for comparison.

### Weighted Consensus

Weighted Consensus uses deterministic trust weights when combining local estimates. It is intended to expose the effect of partially stale or delayed observations.

### Distributed Consensus

Distributed Consensus plans from each agent’s latest locally consolidated estimate. This keeps partition and incomplete-information effects visible at the agent level.

## Scenario catalogue

The platform includes normal observation, single-agent failure, multiple-agent failure, high packet loss, high latency, network partition, conflicting observations, dynamic civilian zones, multiple objects, combined stress, and coupled network failure with high latency.

The failure-injection set contains `byzantine_agent`, `clock_skew`, `message_reordering`, `partial_observation`, `sensor_dropout`, and `stale_state`. These scenarios use conservative proxy mechanisms based on conflict, loss, latency, partition, and failure. They are not complete protocol or sensor-security models.

## Measured repository state

The standard report contains three strategies, 17 scenarios, and 10 deterministic seeds per strategy/scenario cell. This produces 510 simulation runs and 51 cells with `n=10`.

The executed report contains 389 `full` runs, 115 `degraded` runs, and 6 `failed` runs. Failed tiers remain in the report. They are not removed or smoothed.

The report uses schema version 2.0. It contains raw runs, cell aggregates, seed metadata, bootstrap intervals, and a provenance block. The latest public GitHub Actions run for baseline commit [`1a4d6e2`](https://github.com/kava140982-max/CivilianSafetyPlattform/commit/1a4d6e2ffc69ae0fc28073c32843c2c7dfaa413c) succeeded in all three jobs on 2026-12-17: [run 50046082678](https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50046082678).

These results support descriptive statements about this model, this code version, this configuration, and seeds 1–10. They do not establish real-world superiority of one strategy. The repository does not report statistical significance, because it does not implement a complete paired Wilcoxon/Holm pipeline or a formal scenario-by-strategy interaction test.

The timing values are deterministic simulation assumptions. They are not empirical flight or human-factors measurements. Python coverage gates (85% statements, 75% branches) are enforced in CI; their passing does not resolve mutation survivors or establish a safety claim. A focused follow-up killed 20 of the original 299 survivors; the other 279 were not individually analyzed, and the full campaign was not rerun. The project status is `PASS_WITH_LIMITATIONS` as a research/simulation prototype; the technical release remains **BLOCKED** pending survivor triage and other open release gates.

## Metrics

`civilian_residual_risk` is the simulated residual risk in the range 0–1. `observation_coverage` is the share of simulation steps classified as safely observable. `coordination_stability` is a normalized formation and goal-stability score. `communication_reliability` is `messages_delivered / messages_sent`. `fault_tolerance` is the active-agent share after failures.

`safety_blocks` and `emergency_brakes` are event counts. `reaction_time`, `time_to_safe_state`, and `recovery_time` are deterministic simulation metrics measured in seconds. `success_tier` is `full`, `degraded`, or `failed`; `mission_success` is derived from the tier.

## Installation and execution

Julia 1.9 or newer is required. The secure JSON configuration loader uses the declared Julia dependency `JSON3`.

```bash
make reproduce
make test
make fuzz
```

`make reproduce` regenerates `report.json`. `make test` runs the Julia test suite. `make fuzz` runs the deterministic property-fuzz suite.

Direct commands are:

```bash
julia --startup-file=no --project=. scripts/reproduce.jl
julia --startup-file=no --project=. test/runtests.jl
julia --startup-file=no --project=. test/fuzz.jl
```

The central configuration is in `config.json`. The current configuration requests seeds 1–10 through `seed=1` and `runs=10`. The report is written to `report.json`.

## Repository layout

`platform.jl` contains the simulation platform, scenario catalogue, strategy dispatch, timing model, success tiers, aggregation, and report serialization. `types.jl`, `physics.jl`, `comms.jl`, `algorithms.jl`, and `safety.jl` contain the reusable simulation modules. `benchmark_runner.jl` is the command-line benchmark entry point.

`scripts/reproduce.jl` regenerates the report. `test/runtests.jl` contains unit, integration, and regression checks. `test/fuzz.jl` checks deterministic properties over 1,000 generated cases per property loop. `examples/` contains additional configurations.

`STATISTICAL_HARDENING.md`, `MODEL_HARDENING.md`, `TEST_HARDENING.md`, `ROBUSTNESS.md`, `REPRODUCIBILITY.md`, `ADVERSARIAL_AUDIT.md`, `DECISIONS.md`, and `GLOSSARY.md` document methodology, assumptions, limits, and metrics.

The [20-case mutation triage](MUTATION_SURVIVOR_ANALYSIS_2026-12-17.md) and [remaining release-gate plan](RELEASE_GATE_REMEDIATION_PLAN_2026-12-17.md) record the current follow-up. The [commercial-offering page](COMMERCIAL_OFFERINGS.md) is an owner-supplied draft whose certification and service claims have not been independently verified.

## Reproducibility and provenance

The report records the Julia version, configuration SHA-256, code/config source commit, seed list, and run count. Reproduction is deterministic when code, configuration, Julia version, and seed list are identical. Repeating `make reproduce` on the same source state produces the same report hash.

The GitHub publication target is the `main` branch of `kava140982-max/CivilianSafetyPlattform`. The published state must be tied to a verifiable commit and the release checks described in the roadmap.

## License and attribution

Copyright and attribution: **Apophis-Systems**.

This package is released under the **Apache License 2.0**. You may share and adapt the material for any purpose, including commercially, provided that you give appropriate credit, link to the license, and indicate whether changes were made.

Suggested attribution:

> Civilian Family Safety Monitoring Platform — Apophis-Systems, licensed under Apache License 2.0. Adapted material and changes must be indicated.

See `LICENSE` for the full license notice.

## Support

*Buy me a coffee*: `bc1qwa3tajvd04lza05r87ft7mlt7w4pkq66pja69j`

## Responsible publication note

This repository is intended for research, education, and benchmark comparison. Before practical use, the system would require independent safety review, privacy and child-protection review, formal hazard analysis, qualified human oversight, aviation and jurisdictional approval, and validated real-world test procedures. This repository does not provide those approvals.
