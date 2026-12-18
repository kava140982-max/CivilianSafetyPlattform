# Fahrplan-Ausführung – 19. Dezember 2026

## Ergebnis

Der lokal ausführbare Release-/Provenienz-Teil des Fahrplans wurde weiter abgearbeitet. Das Projekt bleibt ausdrücklich ein **Offline-Forschungsbenchmark mit synthetischen Daten**; daraus folgt keine Freigabe für Flug-, Überwachungs-, Alarmierungs-, Evakuierungs- oder sonstige operative Nutzung.

## Umgesetzte Arbeitspakete

- `scripts/release_checks.py` validiert jetzt ein vorhandenes `release_manifest.json` gegen die exakten Hashes von Konfiguration, Report und SBOM sowie gegen ein gültiges Git-Object-ID-Format (`implemented`, lokal getestet).
- `--write-manifest` erzeugt das Manifest reproduzierbar neu; die Bindung an den finalen Commit muss wegen der unvermeidbaren Selbstreferenz außerhalb des eingecheckten Manifests im Release-Build erfolgen (`implemented`, lokal getestet).
- Regressionstests decken ein gültiges Manifest und einen manipulierten Artefakthash ab (`implemented`, 10 Release-Check-Tests bestanden).
- Der Python-CI-Job führt das Manifest-Gate blockierend aus (`implemented` im Workflow, Remote-CI-Lauf noch nicht ausgeführt).
- SBOM und Manifest wurden für den aktuellen Arbeitsbaum neu erzeugt (`implemented`, lokale Integritätsprüfung bestanden).

## Nachweise

| Prüfung | Ergebnis |
|---|---:|
| Vollständige Python-Suite | 452 bestanden, 2 Subtests bestanden |
| Release-Check-Regressionen | 10 bestanden |
| Report-/SBOM-/Schema-Check | bestanden; Integritäts-/Formatprüfung בלבד |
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

Es wurde kein Commit erstellt und nichts zu GitHub gepusht. Vor einem Push ist der exakte Diff einschließlich CI-, SBOM- und Manifeständerungen zu prüfen und freizugeben.
