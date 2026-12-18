# D1 Trace-Vertrag – Read-only-Audit

**Scope:** versionierter, sprachunabhängiger Trace-Vertrag (`civilian-safety-trace/1.0`) für den synthetischen Offline-Forschungsbenchmark.

**Ausgangsrevision:** `0fb3b91a33691badfc8d868e3311eef0ee75be63`

## Befunde

| ID | Severity | Status | Evidenz | Eigenschaft | Beobachtung | Konsequenz |
|---|---|---|---|---|---|---|
| D1-001 | niedrig | PASS | `trace_contract.json`; `scripts/trace_contract.py`; `test_trace_contract.py` | Vertragsversion und Pflichtfelder müssen explizit versioniert sein. | Schema `civilian-safety-trace/1.0` und `contract_version: 1` sind vorhanden; die geforderten Schrittfelder sind maschinenlesbar definiert. | D1-Vertragsform ist reproduzierbar prüfbar. |
| D1-002 | niedrig | PASS | `/tmp/civilian-safety-venv/bin/python -m pytest -q` | Ungültige bzw. nicht endliche Tracewerte müssen fail-closed abgewiesen werden. | 323 Tests und 2 Subtests bestanden; D1 enthält Prüfungen für NaN, unsortierte Agenten, inkonsistente Kommunikationszähler und unbekannte Statuswerte. | Implementierte Validator-Eigenschaft nachgewiesen. |
| D1-003 | niedrig | PASS | `python3 -m compileall -q .`; `scripts/release_checks.py`; `git diff --check` | Artefakte müssen syntaktisch und strukturell konsistent sein. | Syntaxprüfung, Release-/SBOM-Prüfung und Diff-Prüfung erfolgreich. | Keine festgestellte D1-Integritätsverletzung. |
| D1-004 | hoch | NOT TESTED | `command -v julia` ergab `JULIA_UNAVAILABLE` | Julia-Adapter und Cross-Engine-Laufzeitverhalten müssen geprüft werden. | Julia-Runtime ist in dieser Umgebung nicht verfügbar; D2-Adapter wurden bewusst nicht vorweggenommen. | Keine Aussage über Julia-Kompilierbarkeit oder numerische Parität. |
| D1-005 | hoch | OFFEN | Vertrag enthält `parity_claim: none`; bestehender Replay-Vertrag meldet weiterhin Abweichungen. | Eine numerische Python-/Julia-Parität darf erst nach D2/D3 behauptet werden. | Der D1-Vertrag definiert nur die Form; Engine-Semantik, Trace-Erzeugung und Abweichungsklassifikation sind noch offen. | Release-/Einsatzfreigabe bleibt ausgeschlossen. |

## Reproduktion

```text
python3 -m compileall -q .
/tmp/civilian-safety-venv/bin/python -m pytest -q
/tmp/civilian-safety-venv/bin/python scripts/release_checks.py
git diff --check
```

Ergebnis: **323 passed, 2 subtests passed**; Release-Check **PASS** (Integritäts-/Formatprüfung); Julia **NOT TESTED** wegen fehlender Runtime.

## Restunsicherheit und Abgrenzung

Der Vertrag ist kein Nachweis für funktionale Gleichheit, Sicherheit, Zertifizierung, Datenschutz- oder Betriebseignung. Die nächste fachliche Arbeit ist D2: Python- und Julia-Adapter müssen dieselbe normalisierte Trace-Struktur aus tatsächlich ausgeführten Zeitschritten erzeugen. Erst danach sind D3-Abweichungsminimierung und eine belastbare Paritätsaussage möglich.
