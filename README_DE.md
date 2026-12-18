# Civilian Family Safety Monitoring Platform

## Kurz gesagt

Dieses Repository enthält eine zivile, passive Multi-Agent-Simulationsplattform. Sie untersucht, wie mehrere autonome Beobachtungsagenten unter Kommunikationsstörungen, Agentenausfällen, widersprüchlichen Beobachtungen und dynamischen Menschenzonen kooperieren können.

Das System ist ein Forschungs- und Benchmark-Prototyp. Es ist dafür gedacht, Algorithmen unter kontrollierten, reproduzierbaren Simulationsbedingungen zu vergleichen. Es ist nicht als reales Flug-, Überwachungs-, Einsatz- oder Sicherheitssystem zugelassen.

## Was das Projekt ist

Die Plattform simuliert ein passives Flugobjekt, Beobachtungsagenten, eine zivile Menschenzone, Schutzabstände, Kommunikationsverbindungen und Sicherheitsentscheidungen. Die Agenten versuchen nicht, das beobachtete Objekt zu steuern. Sie erzeugen nur Beobachtungs- und Koordinationsdaten sowie sichere Beobachtungsziele.

Die wichtigsten Modellbestandteile sind:

- konfigurierbare Agentenzahl, Zeitschritt, Laufzeit und Zufalls-Seeds,
- lokale Agentenschätzungen statt automatisch vollständiger globaler Information,
- Average-, Weighted- und Distributed-Consensus,
- Paketverlust, variable Latenz und Netzwerkpartitionen,
- Agentenausfälle und Wiederorganisation der verbleibenden Agenten,
- widersprüchliche oder teilweise Beobachtungen,
- dynamische Menschenzonen und No-Fly-Bereiche,
- Safety-Blocks und persistente Emergency-Brake-Entscheidungen,
- JSON-Rohberichte und Zellaggregate,
- reproduzierbare Multi-Seed-Benchmarks,
- deterministische Broad-Phase-Cross-Checks und mehrprofilige Skalierungsbenchmarks.

## Lokale CLI und reproduzierbares Demo

Für einen kleinen, stabilen Einstieg steht eine dependency-freie Adapter-CLI bereit. Sie kapselt den bestehenden Python-Benchmark, ohne dessen Forschungssemantik zu verändern:

```shell
python3 scripts/civilian_safety.py demo
python3 scripts/civilian_safety.py validate artifacts/demo.json
python3 scripts/civilian_safety.py report artifacts/demo.json --output artifacts/demo.html
```

`demo` erzeugt ein versioniertes JSON- und HTML-Artefakt unter `artifacts/`. `benchmark` erlaubt explizite Seeds, Laufzeit und Failure-Zeit. `validate` prüft Schema, Evidenzklasse und Metrikgrenzen. Die CLI behauptet ausdrücklich keine numerische Python-/Julia-Gleichheit; der Julia-Benchmark bleibt ein getrenntes Forschungsartefakt.

Die Sicherheitslogik ist fail-closed: Wenn eine geplante Beobachtungsposition nicht ausreichend sicher geprüft werden kann, wird sie blockiert oder der Agent bleibt stehen.

## Technische Härtung

Die numerischen Python-Core-Pfade verwenden strukturierte, `ValueError`-kompatible Validierungsfehler mit `issue.code` und `issue.field`. Explizite Eingabegrenzen, Shape-/Dtype-/Wertebereichstests und Hypothesis-Grenztests verhindern, dass unbeschränkte Eingaben still in die Simulation gelangen. Der Broad-Phase-Benchmark berichtet zusätzlich Speicherbedarf sowie Bucket-Occupancy, Kandidatenquote und kollokierte Worst-Case-Profile. Diese Messwerte beschreiben die Implementierung und sind keine Echtzeit- oder Sicherheitszertifizierung.

## Was das Projekt ausdrücklich nicht ist

Das Projekt ist keine Drohnensteuerung und keine autonome Einsatzsoftware. Es enthält keine Waffen-, Abschuss-, Fang-, Abfang-, Kollisions-, Zwangslenkungs- oder Interzeptionslogik. Das beobachtete Flugobjekt bleibt ein passives Simulationsobjekt.

Es ist außerdem keine zertifizierte Luftfahrt- oder Personenschutzlösung. Es ersetzt keine formale Gefahrenanalyse, keine Luftfahrtzulassung, keine Remote-ID-/Geofencing-Infrastruktur, keine menschliche Freigabe, keine Datenschutzprüfung und keine zertifizierte Fail-safe-Landung.

Die Begriffe „Sicherheit“, „Emergency-Brake“ und „Menschenzone“ beziehen sich ausschließlich auf die Modelllogik innerhalb dieser Simulation. Sie sind keine Zusicherung realer Sicherheit.

## Was tatsächlich ausgeführt wurde

Der Stand wird auf `main` des GitHub-Repositories `kava140982-max/CivilianSafetyPlattform` veröffentlicht; jeder Push muss die lokalen Prüfungen und die Release-Gates bestehen.

Der reproduzierbare Standardbericht umfasst:

- 3 Koordinationsstrategien,
- 17 Szenarien,
- 10 Seeds pro Strategie×Szenario-Zelle,
- insgesamt 510 Simulationsläufe,
- 51 Zellen mit jeweils `n=10`,
- 389 `full`-Läufe,
- 115 `degraded`-Läufe,
- 6 `failed`-Läufe.

Diese Zahlen stammen aus tatsächlich ausgeführten Läufen im aktuellen Repository und wurden nicht geglättet. Die sechs fehlgeschlagenen Tiers bleiben im Bericht enthalten.

Die Tests ergeben:

- 25/25 Julia-Tests bestanden,
- 6.000/6.000 deterministische Fuzz-Assertions bestanden,
- gültiges JSON-Schema 2.0,
- `messages_delivered ≤ messages_sent` in allen Läufen,
- deterministische Wiederholung des Reports bei identischem Code, Config und Seed-Satz.

## Was wir daraus zulässig ableiten können

Zulässig sind deskriptive Aussagen über den getesteten Modellstand und die konkret verwendeten zehn Seeds. Dazu gehören Mittelwerte, Streuungen, Minima/Maxima, Bootstrap-Intervalle, Unterschiede zwischen Strategien innerhalb einzelner Szenarien und beobachtete Safety-Blocks.

Ebenfalls zulässig ist die Aussage, dass die Implementierung reproduzierbar läuft, wenn Julia-Version, Code, Konfiguration und Seed-Liste identisch bleiben. Die Tests zeigen, dass zentrale Invarianten im geprüften Bereich eingehalten werden.

Die Strategien zeigen im Modell unterschiedliche Verhaltensweisen. Distributed Consensus erzeugt in Kommunikationsstressfällen teilweise mehr Safety-Blocks und niedrigere Koordinationsstabilität. Weighted Consensus liegt in mehreren Latenz- und Stressszenarien beim Restrisiko günstig. Diese Befunde sind kontextabhängig und beziehen sich auf die konkrete Simulation.

## Was wir nicht behaupten dürfen

Aus den 510 Läufen folgt keine allgemeine Aussage, dass eine Strategie real besser oder schlechter ist. Die Seeds 1–10 sind eine feste Replikationsmenge und keine unabhängige empirische Stichprobe aus der realen Welt.

Wir behaupten keine statistische Signifikanz. Der aktuelle Report enthält Bootstrap-Konfidenzintervalle, aber keinen formalen gepaarten Wilcoxon-Test mit Holm-Korrektur und keinen vollständigen Szenario×Strategie-Interaktionstest. Deshalb sind die Ergebnisse deskriptiv und modellgebunden.

Wir behaupten keine reale Reaktionszeit, keine reale Wiederherstellungszeit und keine reale Einsatzwahrscheinlichkeit. Die Zeitmetriken sind transparente, deterministische Modellannahmen. Sie sind nicht aus Flugversuchen, Human-Factors-Daten oder einer zertifizierten Sicherheitsnorm kalibriert.

Wir behaupten nicht, dass die sechs Failure-Injection-Szenarien vollständige Protokoll- oder Sensorsicherheitsmodelle sind. `byzantine_agent`, `clock_skew`, `message_reordering`, `partial_observation`, `sensor_dropout` und `stale_state` werden mit konservativen Proxy-Mechanismen aus Konflikt, Verlust, Latenz, Partition und Ausfall angenähert.

Eine formale Line-/Branch-Coverage von 85 %/75 % wurde in dieser Umgebung nicht gemessen. Diese Zielwerte sind dokumentiert, aber nicht als erreicht auszugeben.

## Szenarien

Der Katalog enthält normale Beobachtung, einzelne und mehrere Agentenausfälle, hohen Paketverlust, hohe Latenz, Netzwerkpartition, widersprüchliche Beobachtungen, dynamische Menschenzonen, mehrere Objekte, kombinierte Belastung sowie gekoppelte Netzwerkausfälle mit hoher Latenz.

Zusätzlich gibt es die sechs Failure-Injection-Szenarien `byzantine_agent`, `clock_skew`, `message_reordering`, `partial_observation`, `sensor_dropout` und `stale_state`. Ihre Semantik und Grenzen sind in `ROBUSTNESS.md` beschrieben.

## Strategien

### Average Consensus

Verwendet den Schwerpunkt der aktiven lokalen Schätzungen. Das ist die einfache Referenzstrategie.

### Weighted Consensus

Verwendet einen gewichteten Schwerpunkt. Agentenschätzungen werden mit deterministischen Vertrauensgewichten kombiniert. Die Strategie ist besonders für Vergleiche unter Latenz und teilweise veralteten Nachrichten vorgesehen.

### Distributed Consensus

Jeder Agent plant ausschließlich anhand seiner eigenen zuletzt konsolidierten lokalen Schätzung. Dadurch bleiben Netzwerkpartitionen und unvollständige Informationen stärker lokal sichtbar.

## Report und Metriken

`report.json` verwendet Schema 2.0. Er enthält Rohdaten pro Lauf, Seeds, Zellaggregate und einen Provenienzblock. Aggregate enthalten mindestens `n`, Mittelwert, Standardabweichung, Median, IQR, Minimum, Maximum und ein deterministisches 95%-Bootstrap-Intervall.

Wichtige Metriken sind:

- `civilian_residual_risk`: modelliertes ziviles Restrisiko im Bereich 0–1,
- `observation_coverage`: Anteil sicher beobachtbarer Schritte im Bereich 0–1,
- `coordination_stability`: normierte Koordinationsstabilität im Bereich 0–1,
- `communication_reliability`: `messages_delivered / messages_sent`,
- `fault_tolerance`: Anteil aktiver Agenten nach Ausfällen,
- `safety_blocks`: Anzahl blockierter riskanter Zielentscheidungen,
- `emergency_brakes`: Anzahl ausgelöster Notbremsereignisse,
- `reaction_time`, `time_to_safe_state`, `recovery_time`: deterministische Simulationsmetriken in Sekunden,
- `success_tier`: `full`, `degraded` oder `failed`.

`mission_success` wird aus dem Success-Tier abgeleitet und nicht mehr pauschal auf `true` gesetzt. Die Schwellen sind dokumentierte Modellentscheidungen und keine realen Sicherheitsgrenzen.

## Lokale Ausführung

Voraussetzung ist Julia 1.9 oder neuer. Für die sichere JSON-Konfigurationsprüfung wird das deklarierte Julia-Paket `JSON3` verwendet.

```bash
make reproduce
make test
make fuzz
```

`make reproduce` erzeugt `report.json` deterministisch neu. `make test` führt die Julia-Test-Suite aus. `make fuzz` prüft 1.000 deterministische Fälle pro generierter Property-Schleife.

## Test- und Härtungsstatus

Die Härtung erzwingt Fail-Closed-Verhalten für leere, mehrdimensionale oder nicht-finite Zeitvektoren in der Reachability-Pipeline. Solche Eingaben führen zu `FAIL_CLOSED` und dürfen nie zu `PASS` werden. Regressionstests prüfen außerdem ungültige Kovarianzen, Dynamikgrenzen, Solver-`UNKNOWN` und das unveränderte Fehlen von Aktuatorbefehlen.

Die Python-Suite wird lokal und in der CI mit `pytest` ausgeführt. Die Julia-Suite und der deterministische Fuzz-Lauf werden in der CI mit Julia 1.10 ausgeführt. Der Workflow reagiert auf Pushes, Pull Requests und manuelle Starts.

```bash
python3 -m pip install -r requirements-production.txt -r requirements-test.txt
python3 -m pytest -q
python3 -m pytest -q test_python_core_adversarial.py test_production_pipeline.py test_phase1_safety_properties.py
coverage run --branch -m pytest -q
mutmut run --max-children 2
make test
make fuzz
```

Die Python-Core-Abnahme läuft in einem eigenen CI-Job ohne Julia. Hypothesis prüft reproduzierbar 30.000 generierte Fälle. Gezielte Mutationen prüfen die zentrale Pipeline und Reachability. Julia bleibt ein getrennter Forschungs-/Benchmarkjob. Der aktuelle Testbericht, Coverage-Werte, Mutationsergebnisse und synthetische Laufzeitmessungen stehen in `PYTHON_CORE_ACCEPTANCE.md` und `python_core_benchmark.json`.

Die SBOM erfasst Python-, Julia-, JSON- und TOML-Dateien rekursiv. Änderungen an diesen Artefakten müssen die Digest-Prüfung und die CI erneut durchlaufen.

Der technische Vertrag der Python-Kernfunktionen steht in [`API_CONTRACT.md`](API_CONTRACT.md). Die aktuelle Klassifikation der Mutation-Survivors und des Performance-Timeouts steht in [`MUTATION_SURVIVOR_CLASSIFICATION.md`](MUTATION_SURVIVOR_CLASSIFICATION.md). Der mehrprofilige Broad-Phase-Benchmark kann mit `make broad-phase-bench` ausgeführt werden; er berichtet p50-, p95- und p99-Zeiten sowie die Gleichheit zum exakten Paar-Oracle. Die Zeiten sind Entwicklungsindikatoren und keine hardwareunabhängigen Echtzeitgrenzen.

`make cross-replay` beziehungsweise `scripts/cross_replay_contract.py` verwendet [`replay_contract.json`](replay_contract.json) als kanonische Eingabe mit identischen Szenarien, Seeds und expliziten absoluten/relativen Toleranzen. Die Ausgabe normalisiert Status, Zähler und Metriken, speichert jede Abweichung in `cross_replay.json` und verwendet `PASS_WITH_DEVIATIONS`, wenn die Vertragsinvarianten gültig sind, aber keine numerische Übereinstimmung innerhalb der Toleranz vorliegt. Das ist ausdrücklich keine numerische Gleichheit oder Zertifizierung der unterschiedlichen Python- und Julia-Modelle.

Direkter Aufruf:

```bash
julia --startup-file=no --project=. scripts/reproduce.jl
julia --startup-file=no --project=. test/runtests.jl
julia --startup-file=no --project=. test/fuzz.jl
```

## Projektstruktur

- `platform.jl`: Simulationskern, Szenarien, Strategien, Timing, Success-Tiers und Reportexport
- `types.jl`: typsichere Simulationsdatenstrukturen
- `physics.jl`: Bewegung, Abstände und Risikofunktionen
- `comms.jl`: Nachrichtenwarteschlange, Verlust und Latenz
- `algorithms.jl`: Consensus und Beobachtungsplanung
- `safety.jl`: Safety-Gates und zivile Erfolgslogik
- `benchmark_runner.jl`: Benchmark-Einstiegspunkt
- `scripts/reproduce.jl`: deterministische Reproduktion
- `test/runtests.jl`: Unit-/Integrations- und Regressionstests
- `test/fuzz.jl`: deterministische Property-Fuzz-Tests
- `config.json`: zentrale Konfiguration mit zehn Seeds
- `examples/`: zusätzliche Beispielkonfigurationen
- `report.json`: ausgeführter Schema-2.0-Bericht

Die methodischen Grenzen und offenen Punkte stehen in `ADVERSARIAL_AUDIT.md`. Weitere Details finden sich in `STATISTICAL_HARDENING.md`, `MODEL_HARDENING.md`, `TEST_HARDENING.md`, `ROBUSTNESS.md`, `REPRODUCIBILITY.md`, `DECISIONS.md` und `GLOSSARY.md`.

Der priorisierte nächste Umsetzungsschritt steht in [`FAHRPLAN.md`](FAHRPLAN.md).

## Lizenz- und Einsatzhinweis

Vor einer Veröffentlichung oder praktischen Nutzung müssen Lizenz, Datenschutz, Verantwortlichkeiten, Sicherheitsanforderungen, Testdaten und Zulassungsfragen separat geklärt werden. Dieses Repository ist ein lokaler Forschungsbenchmark und keine Freigabe für reale autonome Systeme.

## Veröffentlichungsbild

![Apophis-Systems – visuelle Identität](assets/MonochromeVisitenkartenaufSchiefer.png)

Das Bild dient als visuelle Identität dieses Veröffentlichungspakets und ist unter `assets/MonochromeVisitenkartenaufSchiefer.png` enthalten.

## Lizenz und Namensnennung

Urheber- und Namensnennung: **Apophis-Systems**.

Dieses Paket wird unter der **Apache License 2.0** veröffentlicht. Das Material darf geteilt und bearbeitet werden, auch für kommerzielle Zwecke. Voraussetzung ist eine angemessene Namensnennung, ein Link zur Lizenz und ein Hinweis auf Änderungen.

Empfohlene Namensnennung:

> Civilian Family Safety Monitoring Platform — Apophis-Systems, Apache License 2.0. Änderungen gegenüber dem Original sind kenntlich zu machen.

Der vollständige Lizenztext befindet sich in `LICENSE`.

## Veröffentlichung auf Hugging Face

Für ein Hugging-Face-Repository kann der entpackte Inhalt dieses Archivs als Repository-Inhalt verwendet werden. `README.md` dient als zentrale Projektseite. Die ausführlichen Sprachfassungen stehen in `README_DE.md` und `README_EN.md`. Das Bild liegt unter `assets/MonochromeVisitenkartenaufSchiefer.png`.

Für eine reproduzierbare Veröffentlichung sollten `config.json`, `report.json`, der verwendete Git-Commit und die Julia-Version gemeinsam erhalten bleiben. Der Report enthält die Seed-Liste, die Konfigurations-Prüfsumme und weitere Provenienzangaben.

## Einordnung der Ergebnisse

Die 510 Läufe zeigen das Verhalten dieses Simulationsmodells mit den Seeds 1 bis 10. Sie erlauben deskriptive Vergleiche zwischen Average, Weighted und Distributed Consensus. Sie begründen keine Aussage über reale Drohnen, reale Menschenzonen oder reale Einsatzsicherheit.

Die sechs zusätzlichen Failure-Injection-Szenarien sind konservative Proxy-Modelle. Sie bilden nicht jede Eigenschaft eines echten Sensors, Netzwerks oder byzantinischen Agenten ab. Bootstrap-Intervalle sind im Report enthalten. Ein vollständiger gepaarter Signifikanz- und Interaktionstest ist nicht Bestandteil dieser Veröffentlichung.
