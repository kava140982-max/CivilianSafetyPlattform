# Mutations-Triage: Schritt 5 – `x_run_pipeline`

**Stand: 17.12.2026.** Die frische Mutmut-Kampagne meldet keine überlebenden Mutanten in `x_run_pipeline`. Im fokussierten Lauf wurden sechs ausgewählte aktuelle Mutanten getötet. Eine siebte zuvor offene Mutation entfiel durch Entfernung einer ungenutzten lokalen Zuweisung und wird nicht als Kill oder Äquivalenz gewertet.

## Tests und Mutanten

Die Regressionen in `test_mutation_regressions.py` erzwingen die numerische Normalisierung am Eingangsrand. Nichtnumerische Velocity- und Covariance-Werte müssen mit `INPUT_NORMALIZATION_ERROR` fail-closed abgewiesen werden. Ein eigener PASS-Zweig-Test verlangt `human_review_required is False`. Der Solver-Exception-Pfad muss `model_invalid_objects == []` als Liste zurückgeben.

| Aktuelle Mutmut-ID | Mutationsdiff | Unterscheidender Test | Ergebnis |
|---|---|---|---|
| `x_run_pipeline__mutmut_9`, `__mutmut_11` | Velocity-Normalisierung ohne `dtype=float` | `test_pipeline_normalizes_velocity_and_covariance_arrays_at_input_boundary` | KILLED |
| `x_run_pipeline__mutmut_14`, `__mutmut_16` | Covariance-Normalisierung ohne `dtype=float` | `test_pipeline_normalizes_velocity_and_covariance_arrays_at_input_boundary` | KILLED |
| `x_run_pipeline__mutmut_210` | `model_invalid_objects` im REVIEW-Zweig wird `None` statt `[]` | `test_pipeline_solver_exception_records_exact_unknown_and_requires_review` | KILLED |
| `x_run_pipeline__mutmut_225` | `human_review_required` im PASS-Zweig wird `None` statt `False` | `test_pipeline_proof_records_and_solver_call_preserve_both_swept_sets` | KILLED |

Die IDs gelten für den aktuellen Mutmut-Lauf. Die ursprünglichen fünf passenden Records `9`, `11`, `14`, `16` und `210` wurden in `MUTATION_TRIAGE_299.json` mit ihren exakten Diffs und Testbelegen aktualisiert. ID `225` ist ein aktueller Kampagnenmutant und gehört nicht zur ursprünglichen 299er Liste.

Die frühere Mutation, die `n = len(p)` zu `None` änderte, betraf eine ungenutzte lokale Variable. Diese Zuweisung wurde entfernt. Der entsprechende Mutant wird deshalb nicht als getötet oder äquivalent klassifiziert.

## Ausführungsergebnisse

- Gezielte Regressionstests: **82 passed**.
- Vollständige pytest-Suite: **192 passed, 2 subtests passed**; Release-Prüfung: **PASS**.
- Fokussierter Mutmut-Lauf: **6 ausgewählt, 6 killed**, keine Survivors und keine Timeouts.
- Frische vollständige Mutmut-Kampagne: **969 Mutanten**, davon **833 killed**, **135 survived** und **1 timeout**. In dieser Kampagne gab es **0 Survivors in `x_run_pipeline`**.
- Die 135 Survivors und der Timeout außerhalb von `x_run_pipeline` bleiben offen. Die 969er Kampagne ersetzt die frühere Zählung nicht als direkt vergleichbare Quote, da Quellstand und Mutantenauswahl abweichen.

## Belege

- [Vollständiger Kampagnenlog](mutation_evidence/step5_fresh_full_mutmut.log)
- [Mutmut-Survivor-Liste](mutation_evidence/step5_fresh_survivors.txt)
- [Fokussierter Lauf](mutation_evidence/step5_focused_x_run_pipeline.log)
- [Mutantendiffs und Einzelstatus](mutation_evidence/step5_x_run_pipeline_mutants.txt)
