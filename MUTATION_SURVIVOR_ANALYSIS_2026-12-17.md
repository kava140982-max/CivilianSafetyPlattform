# Mutation-Survivor-Triage: 20 gezielte Fälle

**Datum:** 17. Dezember 2026
**Ergebnis:** 20 von 20 ausgewählten Baseline-Survivors wurden im fokussierten Mutmut-Lauf getötet. 279 andere Fälle bleiben ohne individuelle Analyse.
**Umfangsgrenze:** Die Analyse endet nach 20 Fällen und bleibt damit unter dem vorgegebenen Höchstwert 25.

## Lauf und Aussagekraft

Die ursprüngliche vollständige Kampagne meldete 936 Mutanten, davon 637 getötet und 299 Survivors. Danach wurden Tests für die 20 unten aufgeführten, hoch priorisierten Mutanten ergänzt. Ein fokussierter Mutmut-Aufruf mit exakt diesen 20 Mutantennamen meldete 20 Kills. Ein Setvergleich der protokollierten Namen mit den 20 ausgewählten IDs ergab eine exakte Übereinstimmung.

Es wurde kein neuer vollständiger Lauf über 936 Mutanten ausgeführt. Die Zahl 279 ist der unanalysierte Rest der ursprünglichen Survivor-Liste nach den 20 gezielten Fällen. Sie ist kein neu gemessener vollständiger Mutationsscore. Die Ausgangsklassifikation der 299 Fälle ist im Katalog `MUTATION_TRIAGE_299.json` erhalten; für die 20 geprüften Fälle stehen dort jetzt `KILLED` und der Testnachweis.

## Einzelfälle

| # | Mutant | Mutation | Invariante / beobachtbarer Effekt | Unterscheidender Test | Ergebnis |
|---:|---|---|---|---|---|
| 1 | `production_pipeline.x__fail_closed__mutmut_4` | `checked_pairs=0` → `None` | Ein früher Fail-Closed-Pfad hat kein Paar geprüft; Zähler und JSON-Feld müssen `0` bleiben. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 2 | `production_pipeline.x__fail_closed__mutmut_5` | `solver_unknown_pairs=0` → `None` | Ohne Solver-Aufruf muss der UNKNOWN-Zähler eine Zahl `0` sein. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 3 | `production_pipeline.x__fail_closed__mutmut_6` | `model_invalid_objects=[]` → `None` | Eine leere Ergebnisliste bleibt `[]`, auch nach JSON-Serialisierung. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 4 | `production_pipeline.x__fail_closed__mutmut_7` | `proof_records=[]` → `None` | Ohne Solver-Beleg muss die Beweisliste `[]` bleiben. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 5 | `production_pipeline.x__fail_closed__mutmut_18` | `checked_pairs=0` → `1` | Der Fail-Closed-Zähler darf keine nicht ausgeführte Prüfung behaupten. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 6 | `production_pipeline.x__fail_closed__mutmut_19` | `solver_unknown_pairs=0` → `1` | Es kann keinen UNKNOWN-Solverfall ohne geprüftes Paar geben. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 7 | `production_pipeline.x__safe_review__mutmut_4` | `checked_pairs=0` → `None` | Ein REVIEW ohne Paarprüfung muss den Zähler als `0` ausgeben. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 8 | `production_pipeline.x__safe_review__mutmut_5` | `solver_unknown_pairs=0` → `None` | Ein REVIEW ohne Solver-Prüfung hat null UNKNOWN-Paare. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 9 | `production_pipeline.x__safe_review__mutmut_6` | `model_invalid_objects=[]` → `None` | Das Feld bleibt eine Liste und wird als `[]` serialisiert. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 10 | `production_pipeline.x__safe_review__mutmut_7` | `proof_records=[]` → `None` | Ohne Proof bleibt die vereinbarte Listenform `[]` erhalten. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 11 | `production_pipeline.x__safe_review__mutmut_18` | `checked_pairs=0` → `1` | REVIEW darf kein tatsächlich nicht geprüftes Paar zählen. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 12 | `production_pipeline.x__safe_review__mutmut_19` | `solver_unknown_pairs=0` → `1` | Ein Solver-UNKNOWN-Zähler darf `checked_pairs` nicht übersteigen. | `test_pipeline_helpers_and_exact_timeout_boundary` | KILLED |
| 13 | `production_pipeline.x_run_pipeline__mutmut_4` | Positions-Array: `dtype=float` → `dtype=None` | Nicht numerische Werte müssen an der Eingabegrenze als `INPUT_NORMALIZATION_ERROR` fail-closed enden. | `test_pipeline_numeric_arrays_are_normalized_at_the_input_boundary[positions]` | KILLED |
| 14 | `production_pipeline.x_run_pipeline__mutmut_6` | Positions-Array: `dtype=float` entfernt | Gleiche Eingabegrenze; Fehlerdiagnose darf nicht in eine spätere Validierungsphase verschoben werden. | `test_pipeline_numeric_arrays_are_normalized_at_the_input_boundary[positions]` | KILLED |
| 15 | `production_pipeline.x_run_pipeline__mutmut_9` | Geschwindigkeiten: `dtype=float` → `dtype=None` | Nicht normalisierbare Geschwindigkeiten müssen abgefangen werden, nicht ungeprüft in die Dynamikprüfung gelangen. | `test_pipeline_numeric_arrays_are_normalized_at_the_input_boundary[velocities]` | KILLED |
| 16 | `production_pipeline.x_run_pipeline__mutmut_11` | Geschwindigkeiten: `dtype=float` entfernt | Die fehlerhafte String-Geschwindigkeit muss `INPUT_NORMALIZATION_ERROR` ergeben, nicht nur später scheitern. | `test_pipeline_numeric_arrays_are_normalized_at_the_input_boundary[velocities]` | KILLED |
| 17 | `production_pipeline.x_run_pipeline__mutmut_14` | Kovarianzen: `dtype=float` → `dtype=None` | Nicht numerische Kovarianzen müssen am Eingang fail-closed abgewiesen werden. | `test_pipeline_numeric_arrays_are_normalized_at_the_input_boundary[covariances]` | KILLED |
| 18 | `production_pipeline.x_run_pipeline__mutmut_16` | Kovarianzen: `dtype=float` entfernt | Die Eingabenormalisierung muss die Fehlerkategorie erhalten und darf ungültige Arrays nicht downstream verschieben. | `test_pipeline_numeric_arrays_are_normalized_at_the_input_boundary[covariances]` | KILLED |
| 19 | `production_pipeline.x_run_pipeline__mutmut_17` | `n = len(p)` → `n = None` | Ein skalarer Positionswert ist strukturell ungültig und muss während der Normalisierung `FAIL_CLOSED` auslösen. | `test_pipeline_scalar_positions_fail_during_input_normalization` | KILLED |
| 20 | `production_pipeline.x_run_pipeline__mutmut_19` | `error=type(exc).__name__` → `error=None` | Fail-Closed muss den konkreten Fehlertyp für Diagnose und Audit bewahren. | `test_pipeline_rejects_coercion_and_reachability_and_solver_failures_closed` | KILLED |

## Neue Regressionen und Sicherheitswirkung

`test_core_branch_hardening.py` prüft jetzt für `_safe_review` und `_fail_closed` den Zustand, die verpflichtende menschliche Prüfung, das Fehlen eines Aktuatorbefehls, die Zählerwerte, Listenfelder und die serialisierte JSON-Form. Das schließt die konkret geprüften Mutationen an frühen REVIEW- und Fail-Closed-Antworten.

Für Positions-, Geschwindigkeits- und Kovarianz-Arrays verlangt der Test eine explizite `INPUT_NORMALIZATION_ERROR`-Antwort. Ein separater Fall prüft skalare Positionen. Ein weiterer Fall sichert `error=TypeError`. Die Härtung dokumentiert damit die konkrete Fehlerkategorie und verhindert, dass diese Beispiele unbemerkt in eine spätere Pipelinephase verschoben werden.

Die 20 gezielten Kills belegen nur, dass der aktuelle Testbestand diese exakten Mutationen unterscheidet. Sie belegen weder, dass alle Eingaben sicher sind, noch dass die restlichen Survivor semantisch äquivalent oder ungefährlich sind. Die übrigen 279 Fälle bleiben `UNRESOLVED` und sind ein Release-Blocker.
