# Changelog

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
