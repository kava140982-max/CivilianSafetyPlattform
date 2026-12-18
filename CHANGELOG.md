# Changelog

## Breiter technischer Fahrplan (2026-12-19)

- `FAHRPLAN.md` auf den aktuellen Geo-Observation-, M5Stack-GO- und Offline-Cache-Stand aktualisiert.
- Neue Meilensteine für Adapter-SDK, Qualitätsprofile, Replay, Skalierung, Statistik, Reports, Governance und read-only Exporte mit Abnahmekriterien ergänzt.
- Die nächsten drei lokalen Arbeitspakete priorisieren Cache-Fixtures, Adapter-/Qualitätsprofile und Test-/Auswertungstiefe.

## Offline content-addressed cache (2026-12-19)

- Offline-only Cache-Schicht mit SHA-256-Content-Addressing, Atomic-Write, Hash-/Größenprüfung und fail-closed Pfadschutz ergänzt.
- Versioniertes Cache-Manifest mit Quelle, Lizenz/Attribution, Evidenzklasse, Zeitstempel und lokaler Replay-/Staleness-Prüfung ergänzt.
- Kleine synthetische Geo-/STAC-Fixtures, Quellenledger, CLI, Schema-Gate und blockierende Cache-Regressionen ergänzt; es werden keine Live-Daten geladen.
- Lokaler Nachweis: 473 Python-Tests und 2 Subtests bestanden, Release-Check, Kompilierung und Diff-Prüfung bestanden.

## M5Stack GO local telemetry bridge and data catalog (2026-12-19)

- NDJSON-Protokoll, Sequenzprüfung, Offline-Replay und Geo-Observation-Konvertierung für einen M5Stack-GO-Knoten ergänzt.
- Lokaler metadata-only Katalog für Copernicus Sentinel, NASA FIRMS, Copernicus DEM/EMS und OpenStreetMap ergänzt; es werden keine Live-Feeds oder Credentials eingebunden.
- M5Stack- und Kataloggrenzen in `M5STACK_GO_INTEGRATION.md` dokumentiert und als CI-Regressionen abgesichert.

## Geo-observation assurance layer M2-M5 (2026-12-19)

- Versioniertes Offline-Schema für GeoJSON-Beobachtungen mit Datenalter, Auflösung, Confidence, Quellenqualität und SHA-256-Provenienz ergänzt.
- Fünf synthetische Fallstudien für Hochwasser, Feuer, Stromausfall, Kommunikationsausfall und widersprüchliche Quellen ergänzt.
- Dependency-freie Qualitätsgates und ein read-only STAC-Metadatenadapter ergänzt; es werden keine Live-Daten geladen und keine operativen Entscheidungen autorisiert.
- Architektur- und Nutzungsgrenzen in `GEO_OBSERVATIONS.md` dokumentiert; die Geo-Vertragsprüfungen laufen als blockierendes Python-CI-Gate.

## Release manifest provenance gate (2026-12-19)

- `release_checks.py` validiert `release_manifest.json` gegen die aktuellen Artefakthashes und den geprüften Git-Commit.
- Das Manifest-Gate und die Manifest-Datei wurden in den Python-CI-Job aufgenommen; veraltete oder manipulierte Provenienz blockiert den Lauf.
- Regressionstests und ein Ausführungsbericht dokumentieren den Nachweis sowie die weiterhin offenen Julia-, Remote-CI- und unabhängigen Review-Gates.

## F1 technical hardening (2026-12-18)

- Deterministische Worst-Case-Probe für kollokierte Agenten, Kandidatenquote und Bucket-Peak ergänzt.
- Maschinenlesbare Decision-Codes im Python-Core ergänzt, ohne die bestehende JSON-Kompatibilität zu verändern.
- Grenzwerttests für `PASS`, `WARN`, `FAIL`, Bucket-Explosion und ungültige Probeparameter ergänzt.

## E1 packaging and release gates (2026-12-18)

- Installierbares Python-Paket mit `civilian-safety`-Entry-Point und reproduzierbaren Projektmetadaten ergänzt.
- Öffentliche JSON-Schemas für Benchmark-, Trace- und D3-Abweichungsreports ergänzt.
- HTML-Report um deterministische Metrikgrafik und optionale D3-Abweichungsübersicht erweitert; Release-Checks prüfen die veröffentlichten Schemas.

## D3 deviation classification (2026-12-18)

- Versionierten Abweichungsreport-Vertrag `civilian-safety-deviation/1.0` ergänzt.
- Erstabweichung, Feldwerte, Delta, Toleranz und deterministische Klassifikation für Zeitmodell, Kommunikation, Failure-Injection, numerische und Safety-Abweichungen ergänzt.
- Greedy Delta-Debugging für reproduzierbare Szenarien und Regressionstests ergänzt; die Diagnose behauptet keine numerische Parität.

## D2 Python trace adapter (2026-12-18)

- Vollständiges kanonisches Szenarioformat mit Startzustand, Kommunikation, Zeit, Failure-Events und erwarteten Safety-Regeln ergänzt.
- Deterministischen Python-Adapter für `civilian-safety-trace/1.0` mit zehn validierten Zeitschritten und explizitem `NOT_APPLICABLE`-Solverstatus ergänzt.
- Fail-closed-Szenario- und Kommunikationszähler-Regressionen ergänzt; Julia-Adapter und numerische Parität bleiben offen.

## Versioned trace contract D1 (2026-12-18)

- Versionierten, sprachunabhängigen Trace-Vertrag `civilian-safety-trace/1.0` mit vollständiger Szenario- und Zeitschrittstruktur ergänzt.
- Fail-closed-Validator und deterministischer Normalizer für endliche Zahlen, Statuswerte, Agentenlisten und Kommunikationszähler ergänzt.
- D1-Regressionstests, unabhängiger Auditbericht und Fahrplan für D2 bis G ergänzt; numerische Python-/Julia-Parität bleibt ausdrücklich offen.

## Python/Julia replay contract C (2026-12-18)

- Kanonische Replay-Eingabe `replay_contract.json` mit gemeinsamen Szenarien, Seeds sowie absoluten und relativen Toleranzen ergänzt.
- `scripts/cross_replay_contract.py` normalisiert Status, Metriken und Zähler über beide Engines und speichert jede Abweichung mit Schlüssel, Delta und Toleranz.
- `PASS_WITH_DEVIATIONS` trennt gültige Vertragsinvarianten von echter numerischer Parität; `test_cross_replay_contract.py` deckt die neuen Verträge ab.

## Technical hardening B (2026-12-18)

- Zentrale `SafetyValidationError`-, `ShapeValidationError`- und `NumericValidationError`-Verträge mit maschinenlesbarem `issue.code` und `issue.field` ergänzt; bestehende ValueError-Diagnosen bleiben kompatibel.
- Explizite Grenzen für Objektzahl, Forecast-Länge, Zeit, Beschleunigung, Radien, Zellgrößen und deklarierte Dynamik-Bounds ergänzt.
- Hypothesis-Grenztests für Shapes, Grenzwerte und Fehlerklassen ergänzt.
- Broad-Phase-Benchmark um Bucket-Anzahl, Occupancy-Verteilung, Kandidatenquote und speicher-normalisierte Metriken erweitert; kollokierte Szenen bleiben als Worst-Case-Profil sichtbar.

## CLI productization (2026-12-18)

- Dependency-freie CLI `scripts/civilian_safety.py` mit stabilen Befehlen für `demo`, `benchmark`, `report` und `validate` ergänzt.
- Versioniertes JSON-Reportformat `civilian-safety-report/1.0` sowie deterministischer HTML-Report eingeführt.
- Reproduzierbarer Demo-Aufruf und CLI-Regressionstests ergänzt; der Adapter kennzeichnet synthetische Evidenz und die fehlende Python-/Julia-Numerikparität ausdrücklich.

## Release-hardening execution (2026-12-17)

- Gezielte Safety-Core-Regressionen ergänzen Szenario-/Geometrie-/Sweep-/Solvergrenzen; Grid-Broad-Phase liefert für leere Shapes kontrolliert keine Kandidaten und Polygon-Kreis-Intersection lehnt ungültige Radien/Polygone ab.
- CI-Python-Core-Testauswahl erweitert und Coverage-Schwellen von 85 % Statements und 75 % Branches als blockierende Prüfungen konfiguriert.
- Branch-Coverage nach Ergänzung der Härtungstests auf mindestens 75 % angehoben; Mutmut-Survivors erneut ausgewertet.
- CI Actions auf vollständige Commit-SHAs gepinnt; Python-Report-/SBOM-Prüfung, Coverage-Diagnoseartefakte und Julia-Doppelreplay ergänzt.
- `scripts/release_checks.py` ergänzt: Reportstruktur, Config-Hash, interne Run-/Seed-Konsistenz, SBOM-Abgleich und Integritätsmanifest.
- SBOM-Generator schließt flüchtige Laufzeitordner und das zirkuläre Manifest aus.
- Szenario-Proxys und nicht implementierte Semantik dokumentiert; Coverage-Zahlen gemessen und die nicht erreichten Ziele offengelegt.
- Lokale Julia-Tests, Julia-Fuzzing und Benchmark-Reproduktion bleiben `NOT TESTED`, da Julia und Git-Metadaten in der Arbeitsumgebung fehlen.

## Hardening v2

- Multi-Seed-Runner mit 10 Seeds pro Strategie×Szenario-Zelle.
- Versioniertes Report-Schema 2.0 mit Aggregaten, Bootstrap-CIs und Provenienz.
- Deterministische Zeitmetriken und Success-Tiers ergänzt.
- Sechs Failure-Injection-Szenarien ergänzt.
- Property-Fuzzing mit 1.000 Fällen pro Kerninvariante ergänzt.
- Reproduktionskommando, Makefile, lokale CI-Vorlage und Dokumentation ergänzt.
