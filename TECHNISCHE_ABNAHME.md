

## Nachtrag: CI-Optimierung und Julia-Nachweis vom 17.12.2026

### CI-Workflow: umgesetzte Optimierungen

Die Workflow-Konfiguration wurde auf zwei unabhängige Jobs für Python und Julia aufgeteilt. Beide Jobs besitzen ein Zehn-Minuten-Timeout. Dadurch bleiben hängende Solver-, Installations- oder Testprozesse nicht unbegrenzt aktiv.

Für parallele Pushes und Pull Requests ist eine Concurrency-Gruppe aktiviert. Ein neuer Lauf derselben Referenz bricht einen veralteten Lauf ab. Das reduziert doppelte Prüfungen bei schneller Commit-Folge.

Die Workflow-Berechtigungen sind auf `contents: read` begrenzt. Der Python-Job verwendet den Pip-Cache von `setup-python` und bindet den Cache an `requirements-production.txt`. Julia 1.10 wird explizit eingerichtet und über `julia-actions/cache` gecacht.

Die verbleibenden CI-Optimierungspotenziale sind die Pinning-Umstellung aller Drittanbieter-Actions auf vollständige Commit-SHAs, ein expliziter JSON-/SBOM-Validierungsschritt und ein Artefakt-Upload für Testlogs bei Fehlern. Diese Punkte sind Verbesserungen der Lieferketten- und Diagnosequalität, blockieren den lokalen Lauf jedoch nicht.

### Fail-Closed-Prüfung für Zeitvektoren

Die Prüfung liegt in `realtime_reachability.py:41–42`:

```python
if t.ndim != 1 or t.size == 0 or not np.all(np.isfinite(t)):
    raise ValueError("times must be a non-empty finite 1-D array")
```

Damit werden drei Klassen abgewiesen. Ein Zeitvektor muss eindimensional sein. Er muss mindestens einen Eintrag enthalten. Jeder Eintrag muss endlich sein, also weder `NaN` noch `+Inf` oder `-Inf`.

Die Prüfung erfolgt vor Kovarianzberechnung, Reachability-Projektion und Broad Phase. Negative Werte werden anschließend separat abgewiesen. Dadurch können ungültige Zeitwerte keine leere Kandidatenmenge erzeugen, die fälschlich als vollständiger Disjunktheitsnachweis gewertet wird.

Die Fehlerweitergabe erfolgt in `production_pipeline.py:158–164`. `ValueError` aus der Reachability-Schicht wird in `FAIL_CLOSED` übersetzt. Der Zustand setzt `human_review_required=True`, enthält keinen Aktuatorbefehl und markiert die Ursache als `REACHABILITY_COMPUTATION_ERROR`.

Die Regressionstests in `test_production_pipeline.py:64–81` decken leere, `NaN`-, `Inf`- und zweidimensionale Zeitvektoren ab. Jeder dieser Fälle wurde erneut ausgeführt und ergab `FAIL_CLOSED`.

### Julia-Test- und Fuzz-Lauf

Der ausstehende Lauf wurde mit Julia **1.10.10** und `make` ausgeführt:

| Lauf | Ergebnis |
|---|---:|
| `make test` | **21/21 bestanden** |
| `make fuzz` | **6.000/6.000 Assertions bestanden** |

Damit sind die zuvor nur dokumentierten Julia-Ergebnisse in der gehärteten Projektkopie reproduziert. Der frühere Ausführungsblocker war ausschließlich die fehlende Julia-Laufzeit in der Sandbox.

Die Gesamtbewertung verbessert sich dadurch auf **Python 56 Tests bestanden, Julia 21 Tests bestanden und 6.000 Fuzz-Assertions bestanden**. Die fachlichen Punkte zur Julia-Konfigurationsvalidierung und zur unbekannten Szenario-ID bleiben als nächste Härtungsstufe dokumentiert; der kritische Zeitvektorfehler ist behoben und durch Tests abgesichert.


## Umsetzungsnachtrag: Meilenstein M1

Die Priorität-0-Arbeitspakete P0.1 bis P0.3 des Fahrplans wurden umgesetzt. Der Julia-Loader verwendet jetzt `JSON3`, prüft JSON-Struktur, Pflichtfelder, zivile Policy-Flags und numerische Wertebereiche. Unbekannte Szenario-IDs werden abgewiesen. Failure-Injection-IDs werden bei verkleinerten Testkonfigurationen sicher auf verfügbare Agenten abgebildet, ohne ungültige Array-Zugriffe.

Die Julia-Regressionstests umfassen jetzt **25/25 bestandene Tests**. Der deterministische Fuzz-Lauf besteht weiterhin mit **6.000/6.000 Assertions**. Die Python-Suite besteht mit **56 Tests**. Der Benchmarkreport wurde mit der aktualisierten Konfiguration neu erzeugt und enthält weiterhin 510 Läufe. Der Konfigurationshash im Report stimmt mit `config.json` überein.

Die JSON3-Abhängigkeit ist in `Project.toml` und `Manifest.toml` festgehalten. Die CI instanziiert die Julia-Abhängigkeiten vor dem Testlauf. Die technische Abnahme bleibt für die nächste Stufe offen, weil Lieferketten-Pinning der Actions, `actionlint`, CI-Fehlerartefakte und Coverage-Nachweis noch ausstehen.
