# Python Safety-Core: unabhängige Abnahme

**Prüfdatum:** 17. Dezember 2026
**Status:** `BLOCKED` für Gesamtfreigabe; lokaler Python-Core-Prüflauf bestanden, Qualitäts- und Julia-Gates bleiben offen.
**Scope:** Offline-Prüfung der Python-Pipeline und Reachability-Funktionen mit synthetischen Daten. Keine operative, physikalische oder Echtzeitfreigabe.

## Abnahmegrenze und CI-Trennung

Der Workflow `.github/workflows/ci.yml` trennt `python-core-validation` von `julia-research-validation`. Der Python-Job installiert Python-Abhängigkeiten und führt Python-Tests, Mutmut und Coverage aus; er installiert oder startet Julia nicht. Die lokale Ausführung bestätigt diese Julia-Unabhängigkeit durch die damalige Sandbox, in der Julia nicht installiert war.

**Nachtrag zum Remote-CI:** Der öffentliche [GitHub-Actions-Lauf 50046082678](https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50046082678) auf Baseline-Commit [`1a4d6e2ffc69ae0fc28073c32843c2c7dfaa413c`](https://github.com/kava140982-max/CivilianSafetyPlattform/commit/1a4d6e2ffc69ae0fc28073c32843c2c7dfaa413c) endete am 17.12.2026 in allen drei Jobs (`python-core-validation`, `julia-research-validation`, `workflow-lint`) erfolgreich. Das bestätigt den Remote-Workflow für genau diesen Commit, nicht für spätere Änderungen und nicht den Abschluss der offenen Survivors.

`actionlint` 1.7.7 und `python -m compileall -q .` liefen lokal ohne Fehler. Diese lokalen Kontrollen sind vom oben genannten Remote-Lauf getrennte Nachweise.

## Ausgeführte Python-Prüfungen

| Prüfung | Ergebnis | Grenze |
|---|---:|---|
| Vollständige Python-Testsuite | 109 bestanden, 2 Subtests bestanden | Lokale Sandbox, Python 3.12.3 |
| Hypothesis-Properties | 30.000 deterministische Beispiele, drei Properties mit je 10.000 Beispielen | Eingabestrategien und Wertebereiche sind durch die Tests begrenzt |
| Report-/SBOM-Release-Check | Bestanden nach SBOM-Neuerstellung | Integrität und Struktur, keine Modellrichtigkeit |
| `actionlint` | Bestanden | Prüft Workflow-Syntax, nicht Remote-Ausführung |
| `compileall` | Bestanden | Syntaxprüfung, keine Semantik- oder Laufzeitgarantie |
| Gesamt-Branch-Coverage | 77,9 % (405/520) | Ziel 75 % erreicht; wird in CI erzwungen |
| Gesamt-Statement-Coverage | 92,1 % (1.877/2.039) | Ziel 85 % erreicht; wird in CI erzwungen |
| Core-Branch-Coverage | 87,7 % (179/204) | Fünf Kernmodule, ohne Testcode gerechnet |
| Core-Statement-Coverage | 92,3 % (500/542) | Fünf Kernmodule, ohne Testcode gerechnet |

Property-Tests umfassen gültige numerische Zustände und ungültige Zustandsklassen. Zusätzliche generierte Fälle platzieren NaN und ±Inf in Positionen, Geschwindigkeiten, Kovarianzen, Zeitvektoren und `dt`. Gezielte Regressionen decken leere/ungültige Shapes, nicht-monotone Zeiten, Overflow, Modellbounds, Dynamics-Validierung, Tangentialkontakte, Z3-Disjunktheit und Überlappung, unbekannte Solverantworten, `MemoryError`, Timeout-Validierung, Broad-Phase-Superset-Eigenschaften und alle implementierten Entscheidungsausgänge ab: `PASS`, `REVIEW`, `MODEL_INVALID`, `COLLISION_POSSIBLE` und `FAIL_CLOSED`. Neue Branch-Tests prüfen außerdem Eingabevalidierung, elliptische Supportgeometrie, Minkowski- und Sweep-Polygone, konvexe Hülle, Polygon-Kreis-Randfälle, Szenariovalidierung, Time-Layer-Verifikation und Fehlerausgänge. Dabei wurde die Grid-Broad-Phase für leere Eingaben und die Polygon-Kreis-Funktion für ungültige Radien/Polygonformen gehärtet.

Die Solverprüfung reicht nicht zum Nachweis einer Solver-Laufzeitgarantie. Getestet sind die Weitergabe des Timeouts, ungültige Timeoutwerte und ausgewählte Z3-Ergebnisse. Hardware-, Last- und Z3-interne Timeoutverhalten sind nicht abgenommen.

## Mutationstest

Der Mutmut-Lauf wurde nach Löschen von `.mutants` und `.hypothesis` mit `mutmut run --max-children 2` frisch wiederholt. Der frühere Lauf hatte 887 Mutanten, davon 533 getötet und 354 überlebt. Der aktuelle Lauf erzeugte 936 Mutanten, davon 637 getötet und 299 überlebt. Der Survivor-Rohwert sank um 55, obwohl der Mutantenumfang um 49 stieg. Die Kill-Rate stieg von 60,1 % auf 68,1 %. Es gab keine als `suspicious` oder `timeout` klassifizierten Mutanten. Der Umfang ist wegen der geänderten Quellzeilen nicht vollständig identisch.

Die 299 Survivors verteilen sich wie folgt: `batch_reachability` 90, `run_pipeline` 77, `broad_phase_grid` 36, `validate_model_bounds` 25, `validate_dynamics` 23, `broad_phase_pairs` 20, `demo_inputs` 9, `_safe_review` 6, `_fail_closed` 6, `SafetyDecision.to_json` 5 und `_square_outer_polygon` 2. Die vollständige aktuelle Liste liegt in `mutation-results.txt`. Diese Gruppierung beschreibt die Mutantenorte, nicht deren Schweregrad. Kein Survivor gilt ohne Einzelfallbeleg als äquivalent oder als bestätigter Fehler.

Stichproben enthalten eine potenziell verhaltensändernde Mutation in `_fail_closed`, die Gründe durch `None` ersetzt. Weitere Survivors ändern unter anderem Grenzwerte oder Defaultparameter. Einige verändern lediglich Fehlermeldungstext oder Typkonvertierungen, die im getesteten Zahlenbereich gleichwertig sein können. Alle 299 Einzelfälle müssen noch triagiert werden. Der lokale Mutmut-Befehl endet trotz Survivors mit Exitcode 0. CI lädt jetzt die Survivorliste als Diagnoseartefakt hoch; es setzt noch keinen Survivor-Null-Gate.

## Synthetische Laufzeitmessung

`python_core_benchmark.json` enthält fünf Wiederholungen je Größe, 16 Frames pro Lauf und Seed `20261217`. Gemessen wurden Medianzeiten auf der lokalen Sandbox mit Python 3.12.3 und NumPy 2.5.5:

| Objekte | Median pro Lauf |
|---:|---:|
| 50 | 0,00173 s |
| 100 | 0,00492 s |
| 250 | 0,02779 s |
| 500 | 0,10230 s |

Das ist ein synthetisches Mikrobenchmark-Profil. Es belegt weder Echtzeitverhalten noch repräsentative Einsatzlast, Worst-Case-Laufzeit oder Sicherheitswirkung.

## Reproduzierbare Befehle

```bash
python -m pip install -r requirements-production.txt -r requirements-test.txt
python scripts/release_checks.py
python -m pytest -q
coverage erase
coverage run --branch -m pytest -q
coverage report -m
coverage json -o coverage.json
mutmut run --max-children 2
```

Der Mutationstest sollte in einer frischen Arbeitskopie ohne vorhandenes `.mutants`-Verzeichnis wiederholt werden. Die lokale Sandbox verwendete Python 3.12.3, NumPy 2.5.5 und Hypothesis 6.177.1.

## Offene Gates

- Gesamt-Branch-Coverage 77,9 % und Statement-Coverage 92,1 % erreichen die Schwellen. Die CI prüft beide Mindestwerte blockierend.
- 299 Mutation-Survivors bleiben offen. Die aktuelle Liste und Gruppierung erlauben gezielte Triage; Survivors dürfen nicht ungeprüft als äquivalent markiert werden.
- Der Remote-CI-Lauf für Baseline-Commit `1a4d6e2` ist erfolgreich (Run `50046082678`). Für spätere Commits ist jeweils ein eigener grüner Lauf erforderlich.
- Julia 1.10, Julia-Tests, Julia-Fuzzing, Sensitivitäts-/Statistikauswertung und reproduziertes Benchmark-Doppelreplay sind hier `NOT TESTED`. Der separate Julia-Job und offene Fahrplankriterien verhindern die Gesamtfreigabe.
- Unabhängiger Safety-/Security-Review, Lieferkettenreview und externe fachliche Freigaben sind `NOT TESTED`.

## Nicht abgedeckte Aussagen

Diese Prüfungen attestieren keine allgemeine Sicherheit, Wahrheits- oder Vollständigkeitsgarantie, physikalische Modellvalidität, Kollisionsvermeidung im realen Betrieb, Echtzeitfähigkeit, Hardwareintegration, regulatorische Konformität oder Eignung zur Steuerung eines Systems. Das Paket bleibt ein Offline-Forschungsbenchmark mit synthetischen Daten.
