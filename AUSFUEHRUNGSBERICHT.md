# Ausführungsbericht zum technischen Fahrplan

**Stand:** 17. Dezember 2026
**Arbeitsgrundlage:** `CivilianSafetyPlatform-HuggingFace-hardened.tar.gz`
**Entscheidung:** **BLOCKED** für die technische Gesamtfreigabe; die offline durchführbaren Python-Prüfungen und Dokumentationsarbeiten wurden ausgeführt. Der Scope bleibt ein synthetischer, passiver Forschungsbenchmark. Es erfolgte keine Flug-, Überwachungs-, Alarmierungs- oder Evakuierungsfreigabe.

## Arbeitsumfang und Ausgangslage

Das Archiv wurde nach `/home/ubuntu/work/civilian-safety/CivilianSafetyPlatform-HuggingFace` entpackt. Das Archiv selbst hat SHA-256 `110e71742a880369e92a95ba1c01ce6e6f75950e0096e170ee65484a1ced5eb7`. Vor Änderungen wurden SHA-256-Werte für 89 Ausgangsdateien gesichert. Das Archiv enthält kein `.git`-Verzeichnis.

Ein lokales Python-Virtualenv wurde aus den deklarierten Produktions- und Testabhängigkeiten aufgebaut. Es wurden keine globalen Projektpakete installiert. Der finale vollständige Python-Lauf bestand mit 109 Tests und zwei Subtests. Die Python-Core-Properties umfassen 30.000 deterministische Hypothesis-Beispiele.

Die Laufzeitumgebung enthält kein Julia. Die vorhandenen Statusdateien und der gespeicherte Report nennen frühere Julia-Testzahlen und Versionen. Diese Werte wurden in dieser Ausführung nicht neu hergestellt.

## Fahrplanstatus

| Punkt | Ergebnis | Evidenz / offene Bedingung |
|---|---|---|
| P0.1–P0.3 Konfigurations- und Szenariohärtung | Im gelieferten Fahrplan als umgesetzt markiert; vorhandene Python-Regression `unknown scenario` besteht | Julia-Loader, Agentenzahlen 1–5 und Julia-Fehlerpfade hier `NOT TESTED` |
| P1.1 CI-Workflow-Sicherheit | Erledigt im Arbeitsbaum: vorhandene und neue GitHub Actions sind auf vollständige Commit-SHAs gesetzt | `actionlint` 1.7.7 lief ohne Fehler. Absichtlich roter CI-Lauf nicht provoziert; tatsächlicher GitHub-CI-Lauf nicht ausgelöst |
| P1.2 CI-Diagnose und Konsistenz | Implementiert: Report-/SBOM-Prüfung, Logs, Coverage- und Julia-Diagnoseartefakte | Lokaler Report-/SBOM-Check bestanden. CI-Artefakt-Upload nicht live ausgeführt |
| P1.3 Julia-Reportreproduzierbarkeit | CI-Doppelreplay mit byteweisem Vergleich ergänzt | CI nicht ausgeführt. Kein Vergleich mit eingefrorenem Golden-Hash. Lauf aus anderem Arbeitsverzeichnis `NOT TESTED`; Julia-Berichtsgenerator nicht lokal ausgeführt |
| P2.1 Grenzfallmatrix | Release-Prüfungen für doppelte JSON-Schlüssel, NaN, Report-Manipulation, Hashabweichung und SBOM-Abweichung ergänzt | Julia-Grenzwerte für Zeiten, Agenten und Latenzen `NOT TESTED` |
| P2.2 Fail-Closed-Propertytests | Python-Core-Testumfang erweitert und unabhängig von Julia ausführbar | 109 Tests, 2 Subtests, 30.000 deterministische Hypothesis-Beispiele bestanden; Julia-Fault-/Property-Matrix `NOT TESTED` |
| P2.3 Coverage messen | Python-Coverage neu gemessen und Branchziel überschritten | Gesamt: 92,1 % Statements (1.877/2.039), 77,9 % Branches (405/520). Fünf Core-Module: 92,3 % Statements (500/542), 87,7 % Branches (179/204). Ziele 85 %/75 % erreicht. Julia-Coverage `NOT TESTED` |
| P3.1 Szenariosemantik | `SCENARIO_SEMANTICS.md` ergänzt | Dokumentiert, dass `multiple_objects` keine zusätzliche Objektlogik implementiert. Andere genannte Szenarien sind begrenzte Proxys |
| P3.2 Sensitivitätsanalyse | Offen | Zusätzliche Seed-/Parameterbereiche erfordern Julia-Ausführung und getrennte Auswertung |
| P3.3 Inferenzstatistik | Offen | Gepaarte Tests, Mehrfachtestkorrektur und Interaktionseffekte nicht implementiert. Vorhandene Benchmarkaussagen bleiben deskriptiv |
| P4.1 Veröffentlichungspaket | Teilweise erledigt | SBOM und `release_manifest.json` nach den jüngsten Änderungen neu erzeugt; lokaler Report-/SBOM-Check bestanden. Kein verifizierter Git-Commit und keine neue Julia-Reportausführung |
| P4.2 Änderungsprozess | Erledigt für diese Änderungen | `CHANGELOG.md` aktualisiert. Kein unabhängiger Reviewer oder Release-Board benannt |
| P4.3 Freigabegrenzen | Erledigt | Dokumentation hält den Scope als Offline-/Synthetic-Benchmark fest und weist offene Grenzen aus |
| Phasen 0–4 aus dem EU-Härtungsplan | Dokumentationsstände im Archiv geprüft, nicht als Freigaben übernommen | Phase 4 ist standortoffen; Behördenunterlagen sind nicht eingereicht. Phase 5 Pilot und Phase 6 Serienbetrieb bleiben außerhalb dieser Ausführung und nicht autorisiert |

## Verifikation

Die folgenden Kontrollen liefen in dieser Sandbox:

```text
.venv/bin/python -m pytest -q                         109 passed, 2 subtests passed
.venv/bin/python scripts/release_checks.py             PASS
.venv/bin/coverage run --branch -m pytest -q           PASS
.venv/bin/coverage report -m                           92.1% statements; 77.9% branches
go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.7 .github/workflows/ci.yml   PASS
.venv/bin/python -m compileall -q .                   PASS
```

`release_checks.py` prüft Reportpflichtfelder, erlaubte Success-Tiers, interne Run-/Seed-/Aggregate-Konsistenz, Hash der Konfiguration, doppelte JSON-Schlüssel, nichtstandardisierte Zahlen sowie den reproduzierten SBOM-Inhalt. Der Manifest- und SBOM-Hash belegen Byte-Identität, nicht die Wahrheit der Simulationsergebnisse.

## Änderungen

- Actions in `.github/workflows/ci.yml` auf Commit-SHAs gepinnt. Python-CI validiert Report und SBOM, misst Branch-Coverage und lädt Diagnoseartefakte hoch. Julia-CI führt Test, Fuzzing und zwei Reportläufe mit `cmp` aus. `actionlint` ist als eigener CI-Job vorgesehen.
- `scripts/release_checks.py` ergänzt und durch adversariale Tests in `test_release_checks.py` abgedeckt.
- SBOM-Generator schließt virtuelle Umgebungen, generierte Coverage-Diagnose und das zirkuläre Release-Manifest aus. `sbom_phase2.json` und `release_manifest.json` wurden neu erzeugt; der deterministische Release-Check besteht.
- Python-Core-Abnahme ergänzt: eigenständiger Julia-freier CI-Job, drei Hypothesis-Properties mit je 10.000 Beispielen, adversariale Tests, synthetischer Benchmark und gezielter Mutmut-Lauf. Mutationsergebnis steht in `PYTHON_CORE_ACCEPTANCE.md`.
- Gezielt neue Regressionen für Fail-Closed-Begründungen, numerische Reachability-Defaults, Modelbounds, Szenario-Trust-Boundary, Ellipsen-/Polygon-/Sweep-Geometrie, Z3-Time-Layers und Broad-Phase-Randfälle. Grid-Phase liefert für leere Shapes kontrolliert eine leere Kandidatenliste; Polygon-Kreisprüfung validiert Eingabepolygon und Radius.
- Coverage in CI wird nun separat auf mindestens 85 % Statements und 75 % Branches geprüft; Mutmut-Survivors werden als Diagnoseartefakt exportiert.
- `release_manifest.json`, `SCENARIO_SEMANTICS.md`, `AUSFUEHRUNGSBERICHT.md`, Coverage- und Reproduzierbarkeitsdokumentation sowie Changelog aktualisiert.

## Offene Gates und nächste Arbeit

1. In einer vollständigen Git-Arbeitskopie Julia 1.10 installieren und `Pkg.instantiate`, Julia-Tests, 1.000-Seed-Fuzzing und Benchmark-Doppelreplay ausführen.
2. Reporthash und Verhalten aus einem anderen Arbeitsverzeichnis mit echter Julia-Laufzeit prüfen. Julia-Provenienz und ein belastbarer Source-Commit müssen im Report verfügbar sein.
3. Coverageziel erreicht: Gesamt-Statement-Coverage 92,1 %, Branch-Coverage 77,9 %; die fünf Core-Module erreichen 92,3 % beziehungsweise 87,7 %. Julia-Coverage separat messen und niedrige Einzelmodule weiter priorisieren.
4. Nicht implementierte Szenariobedeutungen korrigieren oder die betroffenen Szenarien aus vergleichenden Aussagen ausschließen. Sensitivitäts- und Inferenzstatistik nur nach vorab festgelegtem Analyseplan ergänzen.
5. Unabhängigen Safety-/Security-Review und Lieferkettenprüfung durchführen. Den resultierenden CI-Lauf und Reviewnachweis vor einer Forschungsbenchmark-Veröffentlichung archivieren.
6. Für jede reale UAS-, Kamerabild-, öffentliche Warn- oder Pilotnutzung bleiben Standort, Mitgliedstaat, Verantwortliche, Datenschutz, Luftfahrtzulassung, Sicherheitsnachweis und weitere externe Gates offen. Keine dieser Nutzungen ist durch diese Codearbeiten freigegeben.

## Rücknahme

Die Ausgangsdateien wurden vor den Änderungen gehasht. Für einen vollständigen Rückbau die geänderten Dateien anhand von `BASELINE-SHA256SUMS.txt` mit dem unveränderten Quellarchiv vergleichen und den Ausgangsstand aus dem Archiv neu entpacken. Das Manifest kann mit `python scripts/release_checks.py --write-manifest` neu berechnet werden, nachdem SBOM und Report konsistent vorliegen.

## Nachtrag – Remote-CI-Nachweis für den Git-Baseline-Commit

Am 17. Dezember 2026 wurde der öffentliche GitHub-Actions-Run [50046082678](https://github.com/kava140982-max/CivilianSafetyPlattform/actions/runs/50046082678) für Commit [`1a4d6e2ffc69ae0fc28073c32843c2c7dfaa413c`](https://github.com/kava140982-max/CivilianSafetyPlattform/commit/1a4d6e2ffc69ae0fc28073c32843c2c7dfaa413c) verifiziert. Der Lauf endete erfolgreich; `python-core-validation`, `julia-research-validation` und `workflow-lint` meldeten jeweils `success`. Die Artefakte `python-core-diagnostics` und `julia-research-diagnostics` wurden hochgeladen und waren zum Prüfzeitpunkt nicht abgelaufen.

Dieser Nachweis aktualisiert die damalige Feststellung, dass in der Archiv-Ausführung kein echter Remote-CI-Lauf vorlag. Der Lauf klassifiziert keine Mutanten. Ein späterer fokussierter Nachtest tötete 20 der 299 ursprünglichen Survivor; 279 blieben ohne Einzelanalyse. Der angemessene Status des Forschungs-/Simulationsprototyps lautet `PASS_WITH_LIMITATIONS`; eine technische Gesamtfreigabe bzw. ein Release bleibt **BLOCKED**.

## Nachtrag – gezielte Mutation-Härtung am 17.12.2026

Nach Ergänzung von Regressionen für Fail-Closed-/REVIEW-Rückgaben und Eingabenormalisierung wurden 20 explizit ausgewählte Mutanten aus der ursprünglichen Survivor-Liste erneut ausgeführt. Alle 20 Mutanten wurden durch den fokussierten Mutmut-Lauf getötet; der protokollierte Namebestand stimmt exakt mit den 20 ausgewählten IDs überein. Die vollständige ursprüngliche Kampagne bleibt 936 Mutanten, 637 Kills und 299 Survivor. Für die übrigen 279 Fälle gab es in dieser Phase keine Einzelanalyse und keinen neuen Gesamt-Mutmut-Lauf.

Die aktuelle lokale Python-Suite besteht mit 114 Tests und zwei Subtests. Der Release-Check, die Syntaxprüfung und die SBOM-Prüfung bestehen. Coverage erreicht im CI-relevanten Gesamtlauf lokal 92,23 % Statements und 78,14 % Branches. Für die hier ergänzten Änderungen wurde kein neuer Remote-CI-Lauf gestartet; der dokumentierte GitHub-Lauf gilt weiterhin nur für den Baseline-Commit.

Die technischen Details stehen in `MUTATION_SURVIVOR_ANALYSIS_2026-12-17.md`; die nächste begrenzte Abarbeitungsphase und alle offenen Gates stehen in `RELEASE_GATE_REMEDIATION_PLAN_2026-12-17.md`. Die kommerzielle Angebotsseite bleibt als unbestätigter Entwurf gekennzeichnet. Die technische Gesamtfreigabe bleibt **BLOCKED**.
