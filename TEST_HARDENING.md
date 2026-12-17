# Test Hardening

Die Julia-Fuzz-Suite und die Python-Core-Abnahme sind getrennte Prüfpfade. Der Julia-Fuzz-Test `test/fuzz.jl` enthält 1.000 deterministische Seeds. Der Python-Core-Job benötigt keine Julia-Laufzeit und führt 30.000 deterministische Hypothesis-Propertyfälle aus. Ein grüner Testlauf ist kein Sicherheits- oder Modellvaliditätsnachweis.

`python scripts/release_checks.py` prüft Reportpflichtfelder, Konfigurationshash, Provenienz sowie den deterministisch generierten SBOM-Inventarstand. Diese Prüfungen belegen Format- und Datei-Integrität, nicht die wissenschaftliche Richtigkeit des Reports.

## Python-Core-Prüfungen

Der reproduzierbare Testumfang umfasst gültige und ungültige Zustände, nicht-finite Werte an mehreren Eingabepositionen, ungültige Dimensionen, geometrische Randfälle einschließlich Tangentialkontakt, Z3-Überlappung und -Disjunktheit, Solverfehler und Timeouts, Modellbounds, Broad-Phase-Eigenschaften und Pipeline-Zustände. Ergänzte branchgezielte Tests decken Validatorgrenzen und Fehlerpfade in Geometrie, Sweep und Solver ab. Die vollständige Suite bestand mit **109 Tests und 2 Subtests**. Darin sind drei Hypothesis-Properties mit je 10.000 deterministischen Beispielen enthalten.

## Coverage-Messung

Gemessen am 17. Dezember 2026 mit `coverage.py`, Branch-Modus und der vollständigen Python-Testsuite:

- Statement-Coverage: **92,1 %** (1.877 von 2.039).
- Branch-Coverage: **77,9 %** (405 von 520).
- Das Ziel von mindestens 85 % Statement- und 75 % Branch-Coverage ist in dieser Suite erreicht.
- Die fünf Safety-Core-Module erreichen zusammen 92,3 % Statements (500/542) und 87,7 % Branches (179/204), separat vom Testcode berechnet.
- Julia-Coverage ist `NOT TESTED`; Julia ist in der Ausführungsumgebung nicht installiert.

Die Gesamtmessung erfasst die durch diesen Lauf importierten Python-Module einschließlich Testmodule. Zusätzlich wurden die fünf Kernmodule (`production_pipeline.py`, `realtime_reachability.py`, `safety_engine_prototype.py`, `sweep_and_broadphase.py`, `formal_verifier.py`) getrennt aggregiert. Keine Messung deckt Julia-Laufzeit, Hardware, Sensoren, Echtzeitbedingungen oder externe Betriebsbedingungen ab. Der CI-Workflow exportiert Coverage- und Mutationsdiagnosen und erzwingt mindestens 85 % Statements sowie 75 % Branches.

Reproduzierbarer lokaler Befehl:

```bash
python -m pip install -r requirements-production.txt -r requirements-test.txt
python -m pytest -q
coverage erase
coverage run --branch -m pytest -q
coverage report -m
coverage json -o coverage.json
```

Mutationstest-Ergebnis und Survivors werden in `PYTHON_CORE_ACCEPTANCE.md` einzeln eingeordnet. Die gesamte Suite hat das definierte Coverageziel erreicht; einzelne Module und seltene Fehlerzweige bleiben dennoch unterdeckt. Die Python-Tests attestieren keine physikalische Modellgüte, Sicherheitswirkung oder Echtzeitfähigkeit.
