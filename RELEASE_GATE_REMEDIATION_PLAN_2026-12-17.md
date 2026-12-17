# Maßnahmenplan für die verbleibenden Release-Gates

**Stand:** 17. Dezember 2026
**Entscheidung:** Technische Gesamtfreigabe bleibt `BLOCKED`.
**Geltungsbereich:** ausschließlich synthetischer, passiver Offline-Forschungsbenchmark.

## Kurzstatus

Die Ausgangskampagne umfasste 936 Mutanten: 637 wurden getötet und 299 überlebten. In einer gezielten Nachprüfung wurden 20 der ursprünglichen Survivor mit Regressionstests abgedeckt; der fokussierte Mutmut-Lauf meldete alle 20 als getötet. Die Auswahl ist exakt mit den 20 vorgesehenen Mutant-IDs abgeglichen.

Die übrigen 279 Einträge wurden in dieser Phase nicht einzeln analysiert. Es gab keinen neuen vollständigen 936-Mutantenlauf. Deshalb sind `279 offen` und `20 gezielt getötet` der Fortschritt gegenüber der Ausgangsliste, kein neuer vollständiger Mutationsscore. Die Regressionen stehen in `test_core_branch_hardening.py`.

Ein früherer öffentlicher Actions-Lauf war für Baseline-Commit `1a4d6e2ffc69ae0fc28073c32843c2c7dfaa413c` mit drei erfolgreichen Jobs dokumentiert. Er prüft nicht die hier vorgenommenen Änderungen. Für diesen Arbeitsstand ist kein neuer Remote-CI-Lauf belegt.

## Gates und Abnahmekriterien

| Gate | Priorität | Verantwortung | Ergebnis / Abnahmekriterium | Abhängigkeiten | Aufwand |
|---|---|---|---|---|---|
| G0 – Lokalen Härtungsstand einfrieren | Blocker | Maintainer | Vollständige Python-Suite und `scripts/release_checks.py` bestehen; SBOM entspricht dem Quellbaum; Diff wird geprüft; Änderungen werden in nachvollziehbaren lokalen Commits gesichert. | SBOM nach allen `.py`-/`.json`-Änderungen neu erzeugen. | S |
| G1 – 279 verbleibende Mutanten triagieren | Blocker | Maintainer / Safety-Reviewer | Für jeden Eintrag: Quelldiff, konkrete Verhaltensabweichung, relevante Invariante und unterscheidender Test oder formale Äquivalenzbegründung dokumentiert. Keine ungeprüfte Äquivalenzbehauptung. | Aktueller Katalog und reproduzierbarer Mutmut-Cache; CI-/Entwicklungsumgebung. | L, in begrenzten Etappen |
| G2 – Vollständige Mutation erneut messen | Blocker | Maintainer | Nach Abschluss der geplanten Code-/Teständerungen eine vollständige Mutmut-Kampagne auf dem eingefrorenen Commit ausführen; Gesamtzahl, Kills, Survivors, Suspicious und Timeouts archivieren. | G1 sowie finaler Teststand; nicht bei jeder Zwischenänderung wiederholen. | M–L; tatsächliche Laufzeit vorab nicht belegt |
| G3 – Fail-Closed- und Grenzfallmatrix vervollständigen | Blocker | Python-/Julia-Maintainer | Nicht-finite, leere, skalare, dimensionswidrige und grenzwertige Zeit-, Zustands-, Kovarianz-, Dynamik- und Konfigurationseingaben enden sicher: Python liefert `FAIL_CLOSED`/`REVIEW`; Julia weist unzulässige Eingaben vor einem erfolgreichen Lauf ab. Kein ungültiger Fall wird `PASS`. | G1 priorisiert die konkreten Input- und Geometriepfade. | M |
| G4 – Julia-Abnahme und Reportreproduzierbarkeit | Blocker für Benchmark-Release | Julia-Maintainer | In einer vollständigen Git-Arbeitskopie Julia 1.10.10 und deklarierte Pakete installieren; Tests, Fuzzing mit dokumentiertem Seed-Bereich und Report-Doppelreplay bestehen. Der Report enthält verifizierbaren Commit, Konfigurationshash und Julia-Version. Ein Lauf aus einem anderen Arbeitsverzeichnis erzeugt denselben Reporthash. | G0; echte Git-Arbeitskopie und Julia-Laufzeit. | M |
| G5 – CI für den neuen Commit | Blocker | Maintainer / CI | Nach autorisiertem Push muss der neue Commit alle drei Jobs (`python-core-validation`, `julia-research-validation`, `workflow-lint`) bestehen. Die Diagnoseartefakte müssen abrufbar sein. | G0–G4 soweit CI sie prüft; Remote-Schreibzugriff und Autorisierung. | S, zuzüglich CI-Laufzeit |
| G6 – Lieferkette und Geheimnisse | Blocker | Maintainer / Security-Reviewer | Produktions- und Testabhängigkeiten sind reproduzierbar begrenzt; Mindestversionen sind auf geprüfte Versionen angehoben oder begründet; Actionlint ist über eine unveränderliche, überprüfte Referenz samt Prüfsumme verfügbar. Ein Secret-Scan findet keine echten Schlüssel oder Zugangsdaten. Ausnahmen sind dokumentiert. | Verifizierter Abhängigkeits-/Workflow-Inventar; Review der Lock-/Checksum-Dateien. | M |
| G7 – Unabhängiger Review | Blocker für externe Veröffentlichung | unabhängiger Safety-/Security-Reviewer | Die dokumentierten offenen Review-Befunde werden einzeln mit Evidenz beantwortet; kritische und hohe Befunde sind behoben oder ausdrücklich als Release-Blocker akzeptiert. Der Reviewer prüft auch die neuen Regressionen und den finalen Commit. | G0–G6; Reviewer ohne Autorenschaft an den Änderungen. | M–L, externe Verfügbarkeit offen |
| G8 – Reproduzierbares Release-Paket | Blocker für Release | Release-Verantwortlicher | Aus dem freigegebenen Commit ein minimales Archiv mit Report, Config, SBOM, vollständigem Datei-Inventar und Prüfsummen erzeugen; Archiv frisch extrahieren; Struktur, Hashes, Report-/SBOM-Prüfung und Secret-Scan erneut ausführen. Prüfsummen nicht als digitale Signatur darstellen. | G0–G7; Paket- und Manifestformat festlegen. | M |
| G9 – Statistik und öffentliche Aussagen | Bedingt | Analyseverantwortlicher | Bis zu einer vorab festgelegten Sensitivitäts- und Inferenzanalyse bleiben Strategieaussagen rein deskriptiv. Falls vergleichende Aussagen veröffentlicht werden: gepaarte Tests, Korrektur multipler Vergleiche, Interaktionseffekte und unabhängige Prüfung ausführen. | G4; versionierter Analyseplan. | M–L |
| G10 – Kommerzielle Angebotsseite | Vor öffentlicher Bewerbung | Rechteinhaber / Rechtsprüfung | Aussagen zu „zertifiziert“, Rechtsaktualität, SLA, Gewährleistung und tatsächlich verfügbaren Leistungen fachlich und rechtlich bestätigen oder präzisieren. Bis dahin bleibt `COMMERCIAL_OFFERINGS.md` als vom Inhaber gelieferter, nicht verifizierter Entwurf gekennzeichnet. | Bestätigung durch Rechteinhaber; keine Abhängigkeit für den synthetischen Benchmarktest. | S–M |

`S`, `M` und `L` sind relative Größen, keine Geld- oder Stundenangaben. Laufzeiten und externe Kosten sind hier nicht belastbar bekannt. Für die Mutationskampagne wird deshalb genau ein vollständiger Lauf nach Abschluss der Änderungen eingeplant, nicht einer pro Zwischenstand.

## Kostenschonende Reihenfolge

1. G0 abschließen: lokale Regressionen, SBOM, Release-Check und diff prüfen. Der vorliegende Arbeitsstand wird lokal gesichert; ein Remote-Push wird dadurch nicht ausgeführt.
2. Die nächste Survivor-Runde auf höchstens 25 Fälle begrenzen. Fälle nach Sicherheitswirkung priorisieren. Die Runde endet nach Fall 25; danach werden Restbestand, Befunde und Kosten neu bewertet und ein weiterer begrenzter Plan erstellt. Es startet keine automatische Folgeanalyse.
3. Zuerst die verbleibenden Eingabe- und Zustandsmutationen in `run_pipeline`, `batch_reachability`, `validate_model_bounds` und `validate_dynamics` prüfen. Für jede Mutation nur den kleinsten unterscheidenden Test ergänzen. Vermutete Äquivalenz allein reicht nicht als Abschluss.
4. Nach abgeschlossenen Teständerungen den gezielten Testlauf ausführen. Eine vollständige Mutationskampagne nur einmal am eingefrorenen Stand starten und den vollständigen Ergebnisdatensatz aufbewahren.
5. Julia-, CI-, Lieferketten- und unabhängige Prüfungen erst danach parallelisieren, wenn die nötigen Laufzeiten, Zugänge und Verantwortlichen verfügbar sind.
6. Release-Archiv und öffentliche Freigabe bleiben gesperrt, bis die Blocker geschlossen sind. Der Scope bleibt auf den synthetischen Benchmark begrenzt.

## Konkrete Reihenfolge für offene Survivor

Die Baseline-Funktionsgruppen und die nach dem gezielten Nachtest verbleibenden Mengen lauten:

| Gruppe | Ausgangs-Survivors | Gezielt getötet | Noch nicht einzeln analysiert |
|---|---:|---:|---:|
| `_fail_closed` | 6 | 6 | 0 |
| `_safe_review` | 6 | 6 | 0 |
| `run_pipeline` | 77 | 8 | 69 |
| `batch_reachability` | 90 | 0 | 90 |
| `broad_phase_grid` | 36 | 0 | 36 |
| `validate_model_bounds` | 25 | 0 | 25 |
| `validate_dynamics` | 23 | 0 | 23 |
| `broad_phase_pairs` | 20 | 0 | 20 |
| `demo_inputs` | 9 | 0 | 9 |
| `SafetyDecision.to_json` | 5 | 0 | 5 |
| `_square_outer_polygon` | 2 | 0 | 2 |
| **Summe** | **299** | **20** | **279** |

Die Tabelle zählt Mutanten nach Funktion, nicht nach Risiko. Die 20 gezielt getöteten Fälle waren alle als `HIGH` priorisiert. Für den Rest gilt die ursprüngliche Priorität von 207 `HIGH` und 72 `MEDIUM`; diese Fälle sind nicht einzeln neu bewertet.

## Schlusskriterien

Die technische Forschungsbenchmark-Freigabe kann erst nach G0–G8 entschieden werden. G9 muss vor vergleichenden oder inferenziellen Aussagen abgeschlossen sein. G10 ist zusätzlich vor Veröffentlichung oder Bewerbung kommerzieller Leistungsversprechen nötig.

Keine dieser Arbeiten erteilt eine Freigabe für Flug, Überwachung, Alarmierung, Evakuierung, KRITIS-Einsatz oder ein anderes reales operatives System. Diese Verwendungen benötigen separate, standort- und jurisdiktionsspezifische Nachweise und liegen außerhalb dieses Fahrplans.
