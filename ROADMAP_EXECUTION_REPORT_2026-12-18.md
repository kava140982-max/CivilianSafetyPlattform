# Fahrplan-Ausführung – 18. Dezember 2026

## Nachtrag nach Paritäts- und Lasttestabschluss

Der Commit `0c6ee06` behebt die Kommunikations- und Julia-Risikoabweichungen. Die Python-/Julia-Traces sind für das kanonische und das minimierte Szenario feldgleich. Lokal bestanden 342 Python-Tests, 28 Julia-Plattformtests, 11 Julia-Trace-Tests, 2 deterministische Paritätsvektortests und 6.000 Fuzzfälle. Der Worker-Stresstest mit 1, 2 und 4 persistenten Julia-Workern erreichte auf der 6-CPU-/11-GiB-Umgebung 1.632, 3.360 und 6.436 Requests/s bei ungefähr 373, 746 und 1.469 MiB Peak-RSS.

Das CI-Multi-Szenario-/Multi-Seed-Gate ist umgesetzt. Das Backpressure-/Dauerlastprofil ist mit 12 Profilen dokumentiert; Allokationsprofil und unabhängige Bewertung bleiben offen.

## Punkt 3 – Backpressure-/Dauerlastbenchmark

Der begrenzte Queue-Benchmark wurde mit `scripts/benchmark_worker_backpressure.py` reproduzierbar ausgeführt. Verwendet wurden 256 Queue-Einträge, 2 Sekunden Messdauer je Profil, die Ankunftsraten 1.000/2.500/5.000/10.000 Req/s sowie 1/2/4 persistente Julia-Worker. Alle 12 Profile liefen ohne Workerfehler; das vollständige JSON-Ergebnis liegt unter `artifacts/worker_backpressure_latest.json`.

| Worker | 1.000 Req/s Drop | 2.500 Req/s Drop | 5.000 Req/s Drop | 10.000 Req/s Drop | Peak-RSS ca. |
|---:|---:|---:|---:|---:|---:|
| 1 | 0,00 % | 27,32 % | 61,53 % | 81,46 % | 371 MiB |
| 2 | 0,00 % | 2,06 % | 30,32 % | 64,11 % | 741 MiB |
| 4 | 0,00 % | 0,00 % | 3,63 % | 32,19 % | 1.432 MiB |

Bei 4 Workern wurden bei 5.000 Req/s 9.637 von 10.000 Anfragen angenommen und abgeschlossen; bei 10.000 Req/s sättigt die Queue mit 13.562 angenommenen und 6.438 verworfenen Anfragen. Die Latenz-P95 der abgeschlossenen Worker-Aufrufe blieb in den Profilen überwiegend unter 0,7 ms; die Queue-Wartezeit ist in dieser ersten Messung nicht separat instrumentiert und darf daher nicht mit End-to-End-Anfragelatenz gleichgesetzt werden. Die Ergebnisse sind ein Offline-Forschungsbenchmark, keine Betriebs- oder Safety-Freigabe.

## Ergebnis

Julia 1.10.10 ist in der Arbeitsumgebung installiert. Der Julia-Trace-Adapter ist implementiert und erzeugt das Format `civilian-safety-trace/1.0`. Der Adapter wurde doppelt ausgeführt; seine Ausgaben waren byteidentisch. Der Python-Validator akzeptiert beide Traces.

Der Cross-Engine-Vergleich meldet für das kanonische Szenario `DEVIATION_RECORDED` mit 20 Abweichungen. Die erste Abweichung liegt bei den Kommunikationszählern in Schritt 0: Python zählt zwei verworfene Nachrichten, Julia keine. Eine deterministisch minimierte Eingabe mit zwei Agenten und ohne Failure-Events behält die Abweichung bei und erzeugt zehn Abweichungseinträge. D3-Parität ist deshalb offen und wird nicht als bestanden ausgewiesen.

## Umgesetzte Änderungen

- `scripts/julia_trace.jl`: Julia-Trace-Adapter mit Eingabeprüfung, Simulatoranbindung, Trace-Normalisierung und deterministischer JSON-Ausgabe.
- `test/julia_trace_tests.jl`: Adapter-, Determinismus- und ungültige-Eingaben-Tests.
- `.github/workflows/ci.yml`: Julia-Adaptertest, zweifache Trace-Erzeugung mit `cmp`, Prüfung durch den Python-Vertragsvalidator sowie Ablage des Cross-Engine-Berichts und der Provenienz.
- `sbom_phase2.json`: deterministisches Source-Inventar nach den Änderungen aktualisiert.
- `artifacts/d2d3/`: Python- und Julia-Traces, Cross-Engine-Berichte, minimiertes Szenario und SHA-256-Provenienz.

## Prüfergebnisse

| Prüfung | Ergebnis |
|---|---:|
| Julia-Plattformtests `test/runtests.jl` | 28/28 bestanden |
| Julia deterministisches Fuzzing `test/fuzz.jl` | 6000/6000 bestanden |
| Julia-Trace-Adaptertests nach Validierungserweiterung | 10/10 bestanden |
| Gesamte Python-Test-Suite | 341 bestanden, 2 Subtests bestanden |
| Julia-Trace-Doppelreplay | byteidentisch |
| Python-Vertragsvalidierung der Python- und Julia-Traces | bestanden |
| Release-Berichts-/SBOM-Integritätsprüfung | bestanden |
| Cross-Engine-D2/D3 | `DEVIATION_RECORDED`; Paritätsgate offen |

Der GitHub-Actions-Lauf wurde in dieser Umgebung nicht ausgelöst. Die CI-Änderung ist vorbereitet, aber ein abrufbares Remote-Artefakt kann erst nach Übernahme der Änderungen in GitHub Actions entstehen.

## Offene Punkte aus dem TXT-Fahrplan

| Modul | Status | Noch erforderlich |
|---|---|---|
| D2 Julia-Trace-Adapter | umgesetzt und lokal getestet | CI-Lauf in GitHub Actions als Remote-Nachweis |
| D3 vollständiges Cross-Engine-Gate | offen | Kommunikations- und weitere Trace-Abweichungen beheben oder als Ursachen dokumentieren; Mehrszenario-/Mehrseed-Lauf und minimierte Fälle im CI-Artefakt ausführen |
| E1 Julia-/CI-Release-Gates | teilweise umgesetzt | echter GitHub-Actions-Lauf; Release-Dossier an einem eingefrorenen Commit erstellen |
| F2 kombinierte Grenzfall- und Property-Tests | offen | kombinierte nicht-finite Eingaben, Zeit-/Speicher-/Objektgrenzen und Kommunikationsausfälle als deterministische Regressionen ergänzen |
| F3 Last-, Speicher- und Mutationstests | offen | Speicherbudget festlegen, Julia-Grenzwerte mit Python abgleichen, Mutationsprüfung des Replay- und Vergleichscodes ergänzen |
| G unabhängige Bewertung | offen | unabhängige Reproduktion und fachliche, Safety-/Threat-Model-, Datenschutz-/Governance- sowie Lizenzprüfung durch unabhängige Prüfer veranlassen |

Der Fahrplan ist damit nicht vollständig geschlossen. Die technischen D2-Arbeiten und die lokal überprüfbaren Teile von E1 wurden abgeschlossen. Die externen Review-Gates in G benötigen unabhängige Prüfer; sie lassen sich nicht als Eigenprüfung ausgeben.

## Laufzeit und Arbeitsbaum

Die Runtime liegt in dieser Sandbox unter `/home/ubuntu/.local/julia/julia-1.10.10`; ein Aufrufpfad befindet sich unter `/home/ubuntu/.local/bin/julia`. Sie wurde nicht systemweit auf dem Gerät des Nutzers installiert. Die Repository-Änderungen liegen im lokalen Klon auf Basis von Commit `d1dfc6e`. Es wurde weder ein Commit erstellt noch ein Push an GitHub vorgenommen.

## Nachweise

- [Trace- und D3-Artefakte](artifacts/d2d3/)
- [Provenienz und SHA-256-Werte](artifacts/d2d3/provenance.json)
- [Minimiertes Gegenbeispiel](artifacts/d2d3/minimized_scenario.json)
- [Kanonischer Cross-Engine-Bericht](artifacts/d2d3/canonical_deviation.json)
- [Minimierter Cross-Engine-Bericht](artifacts/d2d3/minimized_deviation.json)
