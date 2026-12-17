# Changelog

## Release-hardening execution (2026-12-17)

- Fail-Closed-/REVIEW-Zähler, Listen-/JSON-Verträge und Eingabenormalisierung mit gezielten Regressionen abgesichert; fokussierter Mutmut-Lauf tötete exakt die 20 ausgewählten Survivor.
- `MUTATION_TRIAGE_299.json` unterscheidet nun 20 gezielt getötete Baseline-Survivors von 279 nicht einzeln analysierten Fällen; kein vollständiger neuer Mutmut-Lauf behauptet.
- Maßnahmenplan für offene Release-Gates und Einzelanalyse der 20 Fälle ergänzt. Das kommerzielle Angebotsmaterial ist als nicht verifizierter, vom Rechteinhaber gelieferter Entwurf gekennzeichnet.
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
