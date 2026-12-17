# Unabhängiger Read-only-Review: CivilianSafetyPlatform

**Scope:** synthetischer Offline-Forschungsbenchmark; Prüfung des Arbeitsbaums und des Fortsetzungsfahrplans. Keine Dateien wurden während des Reviews verändert und keine externen Aktionen ausgeführt.

**Gesamtentscheidung:** **BLOCKED / nicht releasefähig** für den definierten Benchmark-Gate-Stand. Dieser Review ist kein Zertifizierungs- oder Produktionssicherheitsnachweis.

| ID | Bereich | Schweregrad | Evidenz | Status | Maßnahme |
|---|---|---:|---|---|---|
| CSP-001 | Fail-closed / Eingabevalidierung | Kritisch | `platform.jl:116-130`, `platform.jl:247-255` | offen | `failure_times` strikt auf finite, nichtnegative Werte innerhalb der Simulationsdauer validieren; ungültige Eingaben müssen fail-closed blockieren und Negativtests erhalten. |
| CSP-002 | Szenariosemantik | Hoch | `platform.jl:105`, `SCENARIO_SEMANTICS.md:15,27` | offen | `multiple_objects` bis zur Implementierung aus vergleichenden Aussagen entfernen oder explizit als nicht implementiert blockieren. |
| CSP-003 | CI / Lieferkette | Hoch | `requirements-*.txt`, `.github/workflows/ci.yml:28-29,120` | offen | Lock-/Hash-Pinning, reproduzierbare Paketquelle und SHA-Pinning des actionlint-Aufrufs ergänzen. |
| CSP-004 | CI / Mutation-Gate | Hoch | `.github/workflows/ci.yml:34-38,60-72` | offen | Survivor-Triage und sicherheitsrelevante Regressionstests als hartes Gate definieren; Pflichtartefakte nicht nur warnen. |
| CSP-005 | Provenienz | Hoch | `report.json`, `REPRODUCIBILITY.md`, `release_manifest.json` | offen | Commit-/Tree-ID, Julia-/Dependency-Status, Seeds, Config-Hash und Cross-workdir-Vergleich im geprüften Tree archivieren. |
| CSP-006 | Release-Integrität | Hoch | `scripts/release_checks.py`, `release_manifest.json` | offen | Manifest aus dem exakt geprüften Tree erzeugen, Vollständigkeit und Archivbindung prüfen; Hash-Identität nicht als Wahrheitsnachweis behandeln. |
| CSP-007 | Statistik | Hoch | `STATISTICAL_HARDENING.md`, `platform.jl:320-333` | offen | Versionierten Analyseplan vor vergleichenden Aussagen ausführen; gepaarte Vergleiche, FDR-Korrektur und Sensitivität ergänzen. |
| CSP-008 | Proxy-Semantik | Mittel | `SCENARIO_SEMANTICS.md:10-23` | offen | Proxystatus im Output explizit führen und starke Szenarionamen nicht als reale Eigenschaften ausgeben. |
| CSP-009 | Eingabevalidierung | Mittel | `platform.jl:60-82,116-130` | offen | Schema und Loader synchronisieren; Unknown-field-Policy und Validierung aller sicherheitsrelevanten Felder festlegen. |
| CSP-010 | Release-Gates | Hoch | `Fortsetzungsfahrplan_CivilianSafetyPlatform.md:20-27,37-47` | offen | Mutationstriage, echter Remote-CI-Lauf, Julia-/Fuzz-/Doppelreplay, Cross-workdir-Provenienz, Semantik, Analyseplan und Dossier mit Commitbezug abschließen. |

## Positive, begrenzte Kontrollen

- Der Python-Core validiert Shapes, Endlichkeit, Zeiten und Kovarianzen; viele Fehlerpfade werden in `FAIL_CLOSED` übersetzt.
- Solverfehler bzw. `UNKNOWN` führen konservativ zu `REVIEW`; der Prototyp erzeugt keine Aktuatorbefehle.
- Die CI reduziert Berechtigungen auf `contents: read`; mehrere Actions sind SHA-gepinnt.

Diese Kontrollen beseitigen die offenen Gates nicht. Eine Freigabe wird nicht empfohlen.
