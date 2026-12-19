# Fahrplan-Ausführung – Einmal-Lauf 19. Dezember 2026

## Ergebnis

Der lokale Fahrplanlauf wurde in einer zusammenhängenden Ausführung abgeschlossen. Der Scope bleibt ein passiver, offline reproduzierbarer Forschungsbenchmark mit synthetischen oder eingefrorenen lokalen Fixtures. Es wurde keine operative Steuerungs-, Alarmierungs-, Überwachungs- oder Evakuierungsfunktion freigegeben.

## Ausgeführte Nachweise

| Bereich | Ergebnis |
|---|---:|
| Vollständige Python-Suite | 473 bestanden, 2 Subtests |
| Python-Core-/Hardening-Regressionen | 147 bestanden, 2 Subtests |
| Erweiterte Adapter-/Cache-/Geo-/Hardware-/Cross-Domain-Suite | 77 bestanden |
| Julia-Testlauf | 28 bestanden |
| Julia-Fuzzing | 6.000 von 6.000 Fällen bestanden |
| Julia-Reproduktion | 510 Läufe, Seeds 1–10 |
| Julia-Doppelreplay | bytegleich |
| Cross-Replay | `PASS_WITH_DEVIATIONS`; 9 dokumentierte Modellabweichungen |
| Broad-Phase-Skalierung | exakte Oracle-Ergebnisse in allen Profilen identisch |
| Backpressure | 12 Profile erzeugt; Fehlerzähler null, Drops bei Überlast sichtbar |
| Release-Check | bestanden |
| SBOM-/Manifest-Integrität | bestanden |
| Bytecode-Kompilierung | bestanden |
| `git diff --check` | bestanden |

## Ressourcen- und Grenzfallinterpretation

Die kollokierte Hardening-Probe erzeugt bewusst eine Kandidatenquote von `1.0` und endet mit Status `FAIL` (`CANDIDATE_RATIO_EXCEEDED`). Das ist der erwartete fail-closed Nachweis für den Worst Case, nicht ein zu unterdrückender Fehler. Die positiven Skalierungsprofile mit dünnen und dichten Verteilungen bestehen gegen die exakte Oracle-Prüfung.

Das Backpressure-Profil umfasst 12 feste Kombinationen aus Workerzahl, Eingangsrate und Queue-Größe. Bei Überlast werden Anfragen sichtbar verworfen; es gibt keine stillen Workerfehler. Die Messwerte sind Entwicklungskennzahlen und keine Produktionsbudgets.

## Verbleibende externe Gates

- Echter GitHub-Actions-Lauf für den final freigegebenen Commit.
- Unabhängige technische, Safety-/Threat-Model-, Datenschutz-/Governance- und Lizenzreviews.
- Eine numerische Cross-Engine-Gleichheit ist nicht hergestellt; die Modelle bleiben verschieden und Abweichungen werden nur aufgezeichnet.
- Sensitivitäts- und Inferenzstatistik über die deskriptive Benchmarkauswertung hinaus bleibt fachlich zu planen.
- Kein Commit und kein Push wurde in diesem Lauf ausgeführt.

## Artefakte

- `artifacts/worker_backpressure_latest.json`
- `artifacts/hardening_probe_collocated.json`
- `report.json`
- `sbom_phase2.json`
- `release_manifest.json`
