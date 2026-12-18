# Fahrplan-Ausführung – 19. Dezember 2026

## Ergebnis

Der lokal ausführbare Release-/Provenienz-Teil des Fahrplans sowie M2 bis M5 der Geo-Observation-Erweiterung wurden abgearbeitet. Das Projekt bleibt ausdrücklich ein **Offline-Forschungsbenchmark mit synthetischen Daten**; daraus folgt keine Freigabe für Flug-, Überwachungs-, Alarmierungs-, Evakuierungs- oder sonstige operative Nutzung.

## Umgesetzte Arbeitspakete

- `scripts/release_checks.py` validiert jetzt ein vorhandenes `release_manifest.json` gegen die exakten Hashes von Konfiguration, Report und SBOM sowie gegen ein gültiges Git-Object-ID-Format (`implemented`, lokal getestet).
- `--write-manifest` erzeugt das Manifest reproduzierbar neu; die Bindung an den finalen Commit muss wegen der unvermeidbaren Selbstreferenz außerhalb des eingecheckten Manifests im Release-Build erfolgen (`implemented`, lokal getestet).
- Regressionstests decken ein gültiges Manifest und einen manipulierten Artefakthash ab (`implemented`, 10 Release-Check-Tests bestanden).
- Der Python-CI-Job führt das Manifest-Gate blockierend aus (`implemented` im Workflow, Remote-CI-Lauf noch nicht ausgeführt).
- SBOM und Manifest wurden für den aktuellen Arbeitsbaum neu erzeugt (`implemented`, lokale Integritätsprüfung bestanden).
- M2: Versioniertes Geo-Observation-Schema mit WGS84-GeoJSON, Messwert, Confidence, Datenalter, Auflösung, Qualitätsfeldern und SHA-256-Provenienz ergänzt (`implemented`).
- M3: Fünf offline reproduzierbare synthetische Fallstudien für Hochwasser, Feuer, Stromausfall, Kommunikationsausfall und Quellenkonflikte ergänzt (`implemented`).
- M4: Fail-Closed-Qualitätsgate für Freshness, Confidence, Quellenzuverlässigkeit, fehlende Flächen und Bewölkung ergänzt (`implemented`).
- M5: Read-only-Adapter-SDK mit lokalem Fixture-Adapter, STAC-Metadatenadapter, CLI, Dokumentation und blockierendem CI-Test ergänzt (`implemented`; keine Live-Daten und keine operativen Aktionen).
- M5-Hardwarepfad: transportneutrale M5Stack-GO-NDJSON-Brücke mit Sequenz-/Wertevalidierung, lokalem Replay und Geo-Observation-Konvertierung ergänzt (`implemented`; konkrete Firmware-/Sensor-Kalibrierung bleibt hardwareabhängig).
- Lokaler metadata-only Open-Data-Katalog für Sentinel-1/2, NASA FIRMS, Copernicus DEM/EMS und OpenStreetMap ergänzt (`implemented` als Katalog; noch keine Live-Daten heruntergeladen).
- Content-addressed Offline-Cache mit SHA-256, Atomic-Write, Hash-/Größenprüfung, Path-Traversal-Schutz, Staleness-Gate und deterministischer CLI-Verifikation ergänzt (`implemented`; nur lokale Fixtures).
- Cache-Manifest-Schema, Quellenledger, synthetische Geo-/STAC-Fixtures und blockierender CI-Test ergänzt; Lizenz-/Attributionshinweise bleiben im Manifest sichtbar.

## Nachweise

| Prüfung | Ergebnis |
|---|---:|
| Vollständige Python-Suite | 473 bestanden, 2 Subtests bestanden |
| M5Stack-/Geo-Regressionen | 14 gezielte Tests bestanden |
| Offline-Cache-Regressionen | 5 gezielte Tests bestanden |
| Release-Check-Regressionen | 10 bestanden |
| Report-/SBOM-/Schema-Check | bestanden; Integritäts-/Formatprüfung בלבד |
| Cache-CLI-Verifikation | `PASS` für beide lokalen Fixtures |
| Julia-Test/Fuzz/Replay | `not_executed` in dieser Arbeitsumgebung |
| GitHub-Actions-Remote-Lauf | `not_executed` |
| Unabhängige fachliche, Safety-, Datenschutz- und Lizenzprüfung | `not_executed` |

## Verbleibende Fahrplan-Gates

1. Echter GitHub-Actions-Lauf am freigegebenen Commit.
2. Julia-Test, Fuzzing, Cross-Engine-Parität und Doppelreplay im Remote-Runner.
3. Allokations-/Skalierungsanalyse mit festem Zielprofil und Budget.
4. Die vorhandene Mutation-Survivor-Triage ist durchgeführt und dokumentiert. Verbleibende `UNRESOLVED`-Fälle und der separate Timeout-/Skalierungsfall bleiben als explizite Restrisiken bestehen; eine vollständige Neubewertung ist nicht erforderlich.
5. Unabhängige Reproduktion und Reviews durch getrennte fachliche, Safety-/Threat-Model-, Datenschutz-/Governance- und Lizenzprüfer.

Diese Punkte wurden nicht als erledigt markiert, weil sie in der aktuellen Arbeitsumgebung nicht unabhängig nachgewiesen wurden.

## Externe Aktion

Die M2-M5- und Cache-Erweiterung wurde nach ausdrücklicher Freigabe als Commit `7002b7b9f1aed7097df1a7247a0cfb8b88747558` nach `origin/main` gepusht. `git ls-remote` bestätigt denselben Commit auf dem Remote-Branch. Die breite Roadmap in `FAHRPLAN.md` ordnet die nächsten lokalen Arbeitspakete nach Datenverträgen, Cache, Adaptern, Tests, Auswertung und Governance.
