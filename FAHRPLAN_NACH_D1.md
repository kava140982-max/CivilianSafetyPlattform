# Fahrplan nach D1: Trace-Vertrag bis unabhängige Bewertung

**Projekt:** CivilianSafetyPlattform
**Ausgangspunkt:** D1 abgeschlossen
**Ziel:** geprüfter, reproduzierbarer Offline-Forschungsbenchmark
**Technische Gesamtfreigabe:** bleibt bis zum Abschluss der Gates `BLOCKED`

## Aktualisierter Stand – 18.12.2026

D2/D3-Kommunikations- und Trace-Parität ist lokal für das kanonische und das minimierte Szenario erreicht und im Commit `0c6ee06` veröffentlicht. Der nächste Schritt ist ein CI-Gate über mehrere Szenarien und Seeds; verbleibende F-/G-Gates (Backpressure, Speicherprofil, Mutationstiefe und unabhängige Bewertung) bleiben offen.

## Leitentscheidung

Die nächste Arbeit dient der Vergleichbarkeit der Forschungsmodelle. Eine Freigabe für reale Flug-, Überwachungs-, Alarmierungs-, Evakuierungs- oder KRITIS-Nutzung ist nicht Bestandteil dieses Fahrplans.

Der bereits eingeführte Vertrag `civilian-safety-trace/1.0` ist die verbindliche Schnittstelle. Neue Szenarien oder zusätzliche Kennzahlen werden erst nach D2 und D3 aufgenommen.

## Status am Startpunkt

| Bereich | Stand | Nachweis |
|---|---|---|
| Versionierter Trace-Vertrag | abgeschlossen | `trace_contract.json` |
| Kanonischer Szenario-Input | Python-Seite abgeschlossen | `examples/canonical_trace_scenario.json` |
| Python-Trace-Adapter | abgeschlossen für D2-Python-Scope | `scripts/python_trace.py` |
| Fail-closed-Validator und Normalizer | abgeschlossen | `scripts/trace_contract.py` |
| Python-Regression | bestanden | 323 Tests und 2 Subtests |
| Release-/SBOM-Prüfung | bestanden | `scripts/release_checks.py` |
| Julia-Ausführung in der aktuellen Umgebung | offen | Julia-Runtime nicht verfügbar |
| Julia-Trace-Adapter | offen | Julia-Runtime nicht verfügbar |
| Numerische Python-/Julia-Parität | offen | D2-Julia und D3 erforderlich |
| D3-Abweichungsreport und Klassifikation | Python-Seite abgeschlossen | `scripts/deviation_classification.py` |
| Installierbares CLI und öffentliche Schemas | abgeschlossen | `pyproject.toml`, `schemas/` |
| HTML-Report und Release-Schema-Gate | abgeschlossen | `scripts/civilian_safety.py`, `scripts/release_checks.py` |
| F1-Kandidatenquote und Bucket-Peak-Probe | Python-Seite abgeschlossen | `scripts/hardening_checks.py` |
| F1-maschinenlesbare Decision-Codes | Python-Seite abgeschlossen | `production_pipeline.py` |
| Technische Gesamtfreigabe | blockiert | Auditbefund D1-005 |

## M1 – D2: Adapter auf den gemeinsamen Trace bringen

**Ziel:** Beide Engines erzeugen für dasselbe kanonische Szenario dieselbe normalisierte Trace-Struktur.

### Arbeitspakete

1. Einen vollständigen Szenario-Input gegen den D1-Vertrag validieren.
2. Den Python-Lauf pro Zeitschritt um einen Trace-Emitter ergänzen.
3. Den Julia-Lauf pro Zeitschritt um denselben Trace-Emitter ergänzen.
4. Statuswerte, Agentenlisten, Safety-Blocks, Emergency-Brakes, Kandidatenzahl und Solverstatus eindeutig abbilden.
5. Risiko- und Kommunikationswerte auf die im Vertrag festgelegten Namen abbilden.
6. JSON-Ausgabe über den gemeinsamen Normalizer schreiben.
7. Python- und Julia-Traces in getrennten Arbeitsverzeichnissen reproduzieren.

### Abnahmekriterien

- Jeder Trace besteht den D1-Validator.
- Jeder Schritt hat eine eindeutige, aufsteigende Schritt-ID.
- Zeit, Agentenlisten und Zähler sind deterministisch serialisiert.
- Fehlende oder engine-spezifisch nicht verfügbare Werte werden nicht imputiert.
- Die Adapter dokumentieren jede fachliche Abbildung im Code und in Tests.

### Gate M1

`PASS`, wenn beide Adapter mindestens ein gemeinsames kanonisches Szenario vollständig ausführen und die erzeugten Traces byteidentisch normalisieren. Andernfalls `FAILED` oder `BLOCKED`, mit erster abweichender Struktur als Befund.

## M2 – D3: Abweichungen minimieren und klassifizieren

**Ziel:** Jede Abweichung wird reproduzierbar gespeichert und auf den ersten abweichenden Zeitschritt reduziert.

Der Python-seitige Diagnosekern ist umgesetzt. Der vollständige D3-Gate bleibt offen, bis zwei ausgeführte Engine-Traces vorliegen und der Julia-Adapter dieselbe Trace-Struktur erzeugt.

### Arbeitspakete

1. Vergleich auf `(scenario_id, seed, step)` erweitern.
2. Den ersten abweichenden Schritt und das erste abweichende Feld bestimmen.
3. Python-Wert, Julia-Wert, absolute Abweichung und zulässige Toleranz speichern.
4. Szenarien per Delta-Debugging auf die kleinste reproduzierbare Eingabe reduzieren.
5. Ursachen in `numerisch`, `Sortierung`, `Zeitmodell`, `Failure-Injection`, `Kommunikation`, `Safety-Semantik` oder `offen` klassifizieren.
6. Für jede geschlossene Ursache einen Regressionstest hinzufügen.
7. Ungeklärte Abweichungen als offene Befunde behalten.

### Abnahmekriterien

- Kein Vergleich verwirft Abweichungen stillschweigend.
- Jeder Abweichungsfall besitzt einen reproduzierbaren Seed und eine Eingabe.
- Die Toleranzen entsprechen den D1-Regeln.
- Eine Paritätsaussage wird nur für explizit geprüfte Metriken und Szenarien erzeugt.
- Offene Abweichungen verhindern die Formulierung „numerische Python-/Julia-Parität“.

### Gate M2

`PASS_WITHIN_TOLERANCE` nur für den tatsächlich geprüften Bereich. Bei verbleibenden Abweichungen lautet der Gesamtstatus `PASS_WITH_DEVIATIONS`; das ist kein Paritätsnachweis.

## M3 – E1: Paketierung und Release-Gates

**Ziel:** Aus dem Forschungsstand wird ein reproduzierbar installierbares Benchmark-Paket.

Die Python-Seite von E1 ist umgesetzt. Das Julia-Release-Gate und ein echter CI-Lauf bleiben offen, bis Julia und die externe CI-Ausführung verfügbar sind.

### Arbeitspakete

1. CLI als installierbares Kommando in `pyproject.toml` deklarieren.
2. Paketmetadaten, Version und Entry Point ergänzen.
3. JSON-Schema für Benchmark- und Trace-Reports veröffentlichen.
4. HTML-Report mit Abweichungsübersicht und Benchmarkdiagrammen erzeugen.
5. Reproduzierbare Abhängigkeiten und Lockfile-Strategie festlegen.
6. CI-Gates für Trace-Validierung, Report, SBOM, Tests und Reproduktion ergänzen.
7. Versionierte Demo-Artefakte erstellen.
8. Changelog, Baseline-Hash und Testbericht im Release-Dossier bündeln.

### Abnahmekriterien

- Installation in einer frischen Umgebung funktioniert.
- CLI erzeugt validierte Reports und beendet sich bei ungültigen Eingaben mit Fehler.
- CI prüft den Commit, den Quellbaum, die SBOM und die erzeugten Artefakte.
- Ein Release wird nur aus einem verifizierten Commit/Tree erstellt.
- Der Release-Text enthält die Forschungs- und Nutzungsgrenzen.

## M4 – F: Erweiterte technische Härtung

Diese Phase startet erst nach M2 und umfasst:

F1 ist als erster Teil umgesetzt. Die Probe erzeugt für kollokierte Agenten ein deterministisches Ressourcenartefakt und klassifiziert überschrittene Kandidatenquoten als `FAIL`.

- Hypothesis-Tests für kombinierte Grenzfälle.
- Worst-Case-Szenarien mit kollokierten Agenten.
- Lasttests mit kontrolliertem Speicherbudget.
- CI-Schwellen für Kandidatenquote und Bucket-Explosion.
- Strukturierte Fehler- und Statuscodes im Python-Core.
- Deterministische Artefakte für jede Regression.
- Gezielte Mutationstests für Replay- und Vergleichslogik.
- Prüfung identischer numerischer Maximalwerte auf der Julia-Seite.

**Gate:** Jeder neue Grenzfall benötigt einen Test, ein reproduzierbares Artefakt und eine dokumentierte erwartete Eigenschaft. Unklassifizierte Mutation-Survivors bleiben ein offenes Qualitäts-Gate.

## M5 – G: Unabhängige Bewertung

Die unabhängige Bewertung beginnt erst nach stabiler Implementierung und abgeschlossenen Release-Gates.

### Prüfumfang

- Fachliche Prüfung der Szenariosemantik.
- Sicherheits- und Threat-Model-Review.
- Datenschutz- und Governance-Review.
- Lizenz- und kommerzielle Abgrenzung.
- Reproduktion auf einer zweiten Umgebung.
- Optional wissenschaftliche oder technische Begutachtung.

### Abnahmekriterien

- Reviewer arbeiten auf einem eingefrorenen Commit/Tree.
- Prüfinputs, Toolversionen und Ergebnisse sind archiviert.
- Offene Befunde haben Verantwortliche und Folgemaßnahmen.
- Die Einstufung bleibt „geprüfter Forschungsbenchmark“, solange keine separate Einsatzfreigabe vorliegt.

## Empfohlene Reihenfolge

1. D2.1: vollständigen kanonischen Szenario-Input validieren.
2. D2.2: Python- und Julia-Trace-Emitter implementieren.
3. D2.3: Normalisierung und reproduzierbare Trace-Dateien prüfen.
4. D3.1: ersten abweichenden Schritt und erstes Feld erfassen.
5. D3.2: Abweichungen minimieren und klassifizieren.
6. E1.1: CLI, Schema und HTML-Report paketieren.
7. E1.2: CI- und Release-Gates schließen.
8. F: kombinierte Grenzfälle, Speichergrenzen und Mutationstests durchführen.
9. G: unabhängige Reproduktion und Review beauftragen.

## Stop-Regeln

- Bei ungültigem oder nicht endlichem Input startet keine Simulation.
- Bei fehlendem Trace-Feld gibt es keinen Vergleichs-PASS.
- Bei nicht reproduzierbarer Abweichung gibt es keine Paritätsaussage.
- Bei fehlender Julia-Runtime bleibt das Julia-Gate `NOT TESTED`.
- Bei fehlendem Commit-, Tree- oder Artefaktnachweis gibt es kein Release-Gate `PASS`.
- Bei offenen sicherheitsrelevanten Mutation-Survivors bleibt die technische Gesamtfreigabe `BLOCKED`.
