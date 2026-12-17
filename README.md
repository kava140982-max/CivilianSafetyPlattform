# Civilian Family Safety Monitoring Platform

**Apophis-Systems · Apache License 2.0 · Civilian, passive, reproducible multi-agent simulation benchmark**

[![validation](https://github.com/kava140982-max/CivilianSafetyPlattform/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kava140982-max/CivilianSafetyPlattform/actions/workflows/ci.yml)

This repository provides a civilian passive-observation simulation platform for comparing multi-agent coordination under communication loss, latency, partitions, agent failures, conflicting observations, and dynamic protected zones. It contains no weapon, interception, collision, coercive steering, or control logic for the observed object.

Dieses Repository stellt eine zivile Simulationsplattform für passive Beobachtung bereit. Es vergleicht Multi-Agenten-Koordination unter Paketverlust, Latenz, Partitionen, Agentenausfällen, widersprüchlichen Beobachtungen und dynamischen Schutzzonen. Es enthält keine Waffen-, Abfang-, Kollisions-, Zwangslenkungs- oder Steuerungslogik für das beobachtete Objekt.

## Documentation / Dokumentation

- [English detailed README](README_EN.md)
- [Deutsche ausführliche README](README_DE.md)
- [Metrics glossary](GLOSSARY.md) / [Metrik-Glossar](GLOSSARY.md)
- [Adversarial audit](ADVERSARIAL_AUDIT.md) / [Adversarialer Audit](ADVERSARIAL_AUDIT.md)
- [Reproducibility](REPRODUCIBILITY.md) / [Reproduzierbarkeit](REPRODUCIBILITY.md)
- [Technical roadmap after hardening](FAHRPLAN.md) / [Technischer Fahrplan nach der Härtung](FAHRPLAN.md)
- [Current roadmap execution report](ROADMAP_EXECUTION_REPORT_2026-12-17.md) / [Szenariosemantik](SCENARIO_SEMANTICS.md)
- [Mutation survivor triage (20 cases)](MUTATION_SURVIVOR_ANALYSIS_2026-12-17.md) / [Remaining release gates](RELEASE_GATE_REMEDIATION_PLAN_2026-12-17.md)
- [Licensing and commercial-offer draft](COMMERCIAL_OFFERINGS.md)
- [Independent Python Core acceptance](PYTHON_CORE_ACCEPTANCE.md) / [Synthetic load measurements](python_core_benchmark.json)

![Apophis-Systems visual identity](assets/MonochromeVisitenkartenaufSchiefer.png)

## Quick start / Schnellstart

```bash
make reproduce
make test
make fuzz
```

The standard report contains 510 runs: 3 strategies × 17 scenarios × 10 deterministic seeds. Der Standardbericht enthält 510 Läufe: 3 Strategien × 17 Szenarien × 10 deterministische Seeds.

## Hardening and tests / Härtung und Tests

The reachability pipeline is fail-closed for empty, malformed, or non-finite time vectors. These inputs produce `FAIL_CLOSED`, never `PASS`. Regression tests cover this boundary together with invalid covariance, dynamic-bound violations, solver `UNKNOWN`, and the absence of actuator commands.

**Status:** `PASS_WITH_LIMITATIONS` for the verified research/simulation prototype; this is not a certification, production-safety, or compliance claim. The latest public Actions run for baseline commit [`1a4d6e2`](https://github.com/kava140982-max/CivilianSafetyPlattform/commit/1a4d6e2ffc69ae0fc28073c32843c2c7dfaa413c) succeeded in all three jobs on 2026-12-17: [run 50046082678](https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50046082678). A focused follow-up killed 20 of the original 299 survivors; the other 279 were not individually analyzed, and the full campaign was not rerun. The overall technical release remains **BLOCKED** pending the remaining mutation triage and release gates. See the linked follow-up plan and triage report.

Python-Core-Tests laufen unabhängig von Julia in einem eigenen CI-Job. Julia 1.10 wird separat für Simulation und deterministischen Fuzz-Test verwendet. CI startet bei Pushes, Pull Requests und manuell. Der aktuelle erfolgreiche Lauf bestätigt die Python-, Julia- und Workflow-Lint-Jobs für den Ausgangscommit; er klassifiziert die 299 Mutation-Survivors nicht einzeln und ist keine Gesamtfreigabe.

```bash
python3 -m pip install -r requirements-production.txt -r requirements-test.txt
python3 scripts/release_checks.py
python3 -m pytest -q
make test
make fuzz
```

## License / Lizenz

Copyright and attribution: **Apophis-Systems**. Licensed under the [Apache License 2.0](LICENSE). Please preserve attribution and indicate substantive changes.

## Support

*Buy me a coffee*: `bc1qwa3tajvd04lza05r87ft7mlt7w4pkq66pja69j`
