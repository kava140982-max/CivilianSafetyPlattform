# Vollständiger Mutmut-Neulauf – aktueller Quellstand

**Laufdatum:** 18.12.2026 01:21 CET  
**Projektbasis:** `f7d0c414e645a36b5c292bbc3d42ff3b572801b3` (Arbeitsbaum war verändert; der Lauf prüfte die lokale Arbeitskopie, nicht ausschließlich den Commit)  
**Umgebung:** Python 3.12.3, Mutmut 3.10.0, pytest  
**Ergebnis:** 970 Mutationen insgesamt; 910 killed, 59 survived, 1 timeout; 0 skipped/unclassified laut Mutmut-Fortschrittszeile. Mutmut meldete erfolgreiche „clean tests“ und „forced fail test“; Prozessstatus 0.

## Survivors und Timeout nach Funktion

| Funktion | Survived | Timeout |
|---|---:|---:|
| `x::SafetyDecision::to_json` | 5 | 0 |
| `x__square_outer_polygon` | 2 | 0 |
| `x_batch_reachability` | 3 | 0 |
| `x_broad_phase_grid` | 23 | 1 |
| `x_broad_phase_pairs` | 14 | 0 |
| `x_demo_inputs` | 9 | 0 |
| `x_validate_dynamics` | 3 | 0 |

Die 59 Survivor-Namen und der Timeout-Eintrag stehen vollständig in [`full_mutmut_current_2026-12-18_results.txt`](full_mutmut_current_2026-12-18_results.txt). Mutmut-Indizes sind nur für diesen Quellstand gültig und dürfen nicht mit historischen Mutanten-IDs gleichgesetzt werden.

## Aktuelle `x_batch_reachability`-Survivors (Diff-Beleg)

Alle drei sind echte Survivors in dieser Vollkampagne; keiner wird als äquivalent eingestuft.

- `realtime_reachability.x_batch_reachability__mutmut_78`: `t.size > 1` → `t.size >= 1` in der Prüfung auf nicht streng steigende Zeitwerte. Der aktuelle Lauf gibt für diesen Mutanten `survived` an.
- `realtime_reachability.x_batch_reachability__mutmut_201`: Sichtbarkeits-Floor `max(float(visibility_m), 1.0)` → `max(float(visibility_m), 2.0)`. Status `survived`.
- `realtime_reachability.x_batch_reachability__mutmut_222`: Eigenwertauswahl `[:, -1]` → `[:, +1]`. Status `survived`.

Die vollständigen Diffs wurden mit `mutmut show` aus dem aktuellen `.mutants/`-Bestand inspiziert und sind durch die dort genannten Codeänderungen belegt; die historische 90er-Triage (86 KILLED, 3 EQUIVALENT, 1 RESOLVED_BY_REFACTOR) bleibt eine getrennte, archivierte Kohorte.

## Grenzen und nächste Triage

Der Vollrun ersetzt die ältere 969-Mutanten-Messung für den aktuellen Arbeitsbaum; er beweist weder Abwesenheit von Fehlern noch Sicherheit. 59 Survivors und der Timeout bleiben offene Prüffälle, bis ihre individuellen Diffs, Invarianten und unterscheidenden Tests bewertet wurden. Die 3 aktuellen `x_batch_reachability`-Survivors sind eine neue Mutmut-ID-Zuordnung und werden nicht rückwirkend den alten 90 Einträgen zugeschrieben.

**SHA-256 Vollrun-Log:** `b837b2ba1fac1f9eba5a8e8d4f7992541aa1be2dbaf46f871c1220a6eb974b96`  
**SHA-256 Survivor-Liste:** `aa5a40b18c732628b2b26461953b89817662d3d5c14debe1c683c370cebdf231`  
**Vollrun-Protokoll:** [`full_mutmut_current_2026-12-18.log`](full_mutmut_current_2026-12-18.log)
