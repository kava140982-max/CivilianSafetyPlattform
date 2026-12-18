# Civilian Family Safety Monitoring Platform

**Apophis-Systems · Apache License 2.0 · Civilian, passive, reproducible multi-agent simulation benchmark**

This repository provides a civilian passive-observation simulation platform for comparing multi-agent coordination under communication loss, latency, partitions, agent failures, conflicting observations, and dynamic protected zones. It contains no weapon, interception, collision, coercive steering, or control logic for the observed object.

Dieses Repository stellt eine zivile Simulationsplattform für passive Beobachtung bereit. Es vergleicht Multi-Agenten-Koordination unter Paketverlust, Latenz, Partitionen, Agentenausfällen, widersprüchlichen Beobachtungen und dynamischen Schutzzonen. Es enthält keine Waffen-, Abfang-, Kollisions-, Zwangslenkungs- oder Steuerungslogik für das beobachtete Objekt.

## Documentation / Dokumentation

- [English detailed README](README_EN.md)
- [Deutsche ausführliche README](README_DE.md)
- [Metrics glossary](GLOSSARY.md) / [Metrik-Glossar](GLOSSARY.md)
- [Adversarial audit](ADVERSARIAL_AUDIT.md) / [Adversarialer Audit](ADVERSARIAL_AUDIT.md)
- [Reproducibility](REPRODUCIBILITY.md) / [Reproduzierbarkeit](REPRODUCIBILITY.md)
- [Technical roadmap after hardening](FAHRPLAN.md) / [Technischer Fahrplan nach der Härtung](FAHRPLAN.md)
- [Roadmap execution report](AUSFUEHRUNGSBERICHT.md) / [Szenario semantics and proxy limits](SCENARIO_SEMANTICS.md)
- [Independent Python Core acceptance](PYTHON_CORE_ACCEPTANCE.md) / [Synthetic load measurements](python_core_benchmark.json)

![Apophis-Systems visual identity](assets/MonochromeVisitenkartenaufSchiefer.png)

## Quick start / Schnellstart

```bash
make reproduce
make test
make fuzz
```

The local Python adapter also provides a small reproducible demo and versioned
JSON/HTML artifacts:

```bash
python3 scripts/civilian_safety.py demo
python3 scripts/civilian_safety.py validate artifacts/demo.json
python3 scripts/civilian_safety.py report artifacts/demo.json --output artifacts/demo.html
```

This adapter wraps the existing synthetic benchmark only. It does not claim
numerical Python/Julia parity, operational safety, certification, or hardware
control.

The standard report contains 510 runs: 3 strategies × 17 scenarios × 10 deterministic seeds. Der Standardbericht enthält 510 Läufe: 3 Strategien × 17 Szenarien × 10 deterministische Seeds.

## Hardening and tests / Härtung und Tests

The reachability pipeline is fail-closed for empty, malformed, or non-finite time vectors. These inputs produce `FAIL_CLOSED`, never `PASS`. Regression tests cover this boundary together with invalid covariance, dynamic-bound violations, solver `UNKNOWN`, and the absence of actuator commands.

Python-Core-Tests laufen unabhängig von Julia in einem eigenen CI-Job. Julia 1.10 wird separat für Simulation und deterministischen Fuzz-Test verwendet. CI startet bei Pushes, Pull Requests und manuell. Die Python-Prüfergebnisse und offenen Abnahmegates stehen in `PYTHON_CORE_ACCEPTANCE.md`; die Gesamtfreigabe bleibt blockiert, solange Julia- und Qualitätsgates offen sind.

```bash
python3 -m pip install -r requirements-production.txt -r requirements-test.txt
python3 scripts/release_checks.py
python3 -m pytest -q
make test
make fuzz
```

## License / Lizenz

Copyright and attribution: **Apophis-Systems**. Licensed under the [Apache License 2.0](LICENSE). Please preserve attribution and indicate substantive changes.
