# Technischer Fahrplan nach der Härtung

## Aktualisierter Stand – 18.12.2026

Die zuvor offenen Julia-/Trace-Gates wurden im Commit `0c6ee06` lokal geschlossen: Python und Julia liefern für die geprüften kanonischen und minimierten Szenarien feldgleiche normalisierte Traces. Die Kommunikationssemantik verwendet einen gemeinsamen deterministischen Zufallsstrom; ausgefallene Agenten werden in beiden Risikoauswertungen identisch ausgeschlossen. Die lokale Verifikation umfasst 342 Python-Tests, Julia-Plattform-/Trace-Tests, 6.000 Fuzzfälle und Worker-Lasttests mit 1, 2 und 4 persistenten Julia-Workern.

Das Multi-Szenario-/Multi-Seed-Paritätsgate ist in Commit `83ff81c` umgesetzt. Punkt 3 des Fahrplans ist ebenfalls umgesetzt: Der reproduzierbare Backpressure-/Dauerlastbenchmark mit begrenzter Queue, 12 Profilen und JSON-Artefakt zeigt die Sättigungsgrenzen der 1/2/4-Worker-Konfigurationen. Die technische Gesamtfreigabe bleibt wegen fehlendem Remote-CI-Nachweis, offener Allokationsanalyse und unabhängiger Reviews `BLOCKED`.

## Ausführungsstand 17.12.2026

Teilweise ausgeführt; technische Gesamtfreigabe bleibt `BLOCKED`. Python-Core-Abnahme läuft als separater CI-Job ohne Julia. Die vollständige Python-Suite besteht mit 109 Tests und zwei Subtests, darunter 30.000 deterministische Hypothesis-Beispiele. Coverage: 92,1 % Statements und 77,9 % Branches; beide Ziele sind erreicht und als CI-Schwellenwerte verankert. Der frische Mutmut-Lauf tötete 637 von 936 Mutanten; 299 Survivors verbleiben und sind noch nicht einzeln triagiert. Julia, Git-Metadaten, Julia-Tests/Fuzzing und Report-Doppelreplay waren in der Arbeitsumgebung nicht verfügbar. Julia-Abnahme, P3.2/P3.3 und externe Betriebs-/Behördengates bleiben offen. Einzelheiten: `AUSFUEHRUNGSBERICHT.md` und `PYTHON_CORE_ACCEPTANCE.md`.

## Zielbild

Das Projekt soll als reproduzierbarer Forschungsbenchmark freigegeben werden. Die Freigabe gilt ausschließlich für Offline-Simulation und synthetische Daten. Eine reale Flug-, Überwachungs-, Einsatz- oder Sicherheitssystemfreigabe ist kein Ziel dieses Fahrplans.

## Status zum 17.12.2026

Historischer Baseline-Stand des vorherigen Durchlaufs: Die unmittelbare Fail-Closed-Schwachstelle für Zeitvektoren war behoben. Die dort dokumentierten Testzahlen sind nicht das Endergebnis dieses Durchlaufs; aktuelle Resultate stehen im Ausführungsbericht.

Die Konfigurations- und Szenariohärtung aus Priorität 0 ist umgesetzt. Die technische Gesamtfreigabe bleibt bis zur Abarbeitung der Lieferketten- und Qualitätsnachweise aus Priorität 1 und 2 auf `Request Changes`.

## Eigenständige Python-Core-Abnahme — lokal ausgeführt, Gesamtgate offen

Der Python-Safety-Core wird ohne Julia geprüft. `.github/workflows/ci.yml` enthält den separaten Job `python-core-validation`; der Julia-Forschungsjob bleibt `julia-research-validation`. Die lokale Suite bestand mit 109 Tests und zwei Subtests. Drei Hypothesis-Properties decken 30.000 deterministische Beispiele ab. Der CI-Job ist lokal strukturell geprüft, aber ein echter GitHub-CI-Lauf wurde nicht gestartet.

Die Statement-Coverage beträgt 92,1 % und überschreitet das Ziel von 85 %. Die Branch-Coverage beträgt 77,9 % und überschreitet das Ziel von 75 %. Der Mutmut-Lauf tötete 637/936 Mutanten; 299 Survivors liegen in `mutation-results.txt` und müssen noch einzeln triagiert werden. Das ist eine gemessene Reduktion gegenüber dem früheren Lauf mit 354 Survivors, bei zugleich geänderter Mutantenmenge. Diese Abnahme belegt weder physikalische Modellgüte noch Echtzeitfähigkeit.

## Priorität 0: Eingabe- und Szenariohärtung abschließen — umgesetzt

### P0.1 Konfiguration auf einen echten JSON-Parser umstellen

**Problem:** Der Julia-Loader liest `config.json` mit regulären Ausdrücken. Dadurch fehlt eine belastbare Schema- und Typprüfung.

**Maßnahme:** Einen geprüften JSON-Parser als deklarierte Julia-Abhängigkeit verwenden oder einen klar begrenzten, getesteten Parseradapter einführen. Die Python- und Julia-Einstiegspunkte müssen dasselbe Konfigurationsschema und dieselben Wertebereiche verwenden.

**Abnahmekriterien:**

- Ungültiges JSON wird vor der Simulation abgewiesen.
- Falsche Typen, fehlende Pflichtfelder und unbekannte sicherheitsrelevante Felder werden abgewiesen.
- `agents`, `duration`, `dt`, Paketverlust und Latenzen haben explizite Wertebereiche.
- Python- und Julia-Validierung liefern für dieselbe Testmatrix dasselbe Ergebnis.

### P0.2 Unbekannte Szenario-IDs ablehnen

**Problem:** Ein unbekannter Szenarioname fällt derzeit still auf `normal` zurück.

**Maßnahme:** `scenario_for()` muss unbekannte Namen mit einer validierungsbezogenen Fehlermeldung ablehnen. Der Metadatenname in `config.json` ist von der tatsächlich ausgeführten Szenario-ID zu trennen.

**Abnahmekriterien:**

- Tippfehler erzeugen keinen Benchmarklauf.
- Der Fehler enthält den ungültigen Namen und die zulässigen Szenarien.
- Ein Test deckt einen unbekannten Szenarionamen ab.

### P0.3 Agentenzahl und Failure-Injection konsistent machen

**Problem:** Mehrere Szenarien referenzieren Agenten 4 und 5. Kleine Agentenzahlen können dadurch aus dem gültigen Indexbereich laufen.

**Maßnahme:** Szenarioausführung vor dem Start auf Kompatibilität prüfen. Entweder werden nicht ausführbare Szenarien sauber abgewiesen oder Failure-IDs werden explizit und dokumentiert relativ zur Agentenzahl aufgelöst.

**Abnahmekriterien:**

- Tests mit 1, 2, 3, 4 und 5 Agenten laufen deterministisch.
- Kein Indexfehler kann als erfolgreicher Benchmarklauf erscheinen.
- Der Report dokumentiert übersprungene oder angepasste Failure-Injections.

## Priorität 1: CI und Lieferkette absichern

### P1.1 Workflow-Sicherheit erhöhen

**Maßnahme:** Drittanbieter-Actions auf vollständige Commit-SHAs pinnen. Die bestehende Einschränkung auf `contents: read`, Concurrency, Caching und Timeouts beibehalten.

**Abnahmekriterien:**

- `actionlint` läuft ohne Fehler.
- Alle Actions sind SHA-gepinnt oder durch eine dokumentierte Ausnahme begründet.
- Ein absichtlich fehlschlagender Test erzeugt einen roten CI-Lauf.

### P1.2 CI-Diagnose verbessern

**Maßnahme:** Bei Fehlern Testlogs, Report und SBOM als Artefakte hochladen. JSON-, SBOM- und Report-Konsistenz als eigene Prüfschritte ausführen.

**Abnahmekriterien:**

- Fehlgeschlagene Läufe enthalten verwertbare Logs.
- Der Report wird gegen seine Pflichtfelder und Invarianten geprüft.
- Die SBOM wird aus dem geprüften Arbeitsbaum reproduziert und verglichen.

### P1.3 Reproduzierbarkeit des Julia-Reports absichern

**Maßnahme:** Julia-Version, Konfigurationshash, Commit und Seed-Liste als CI-Ausgabe und Report-Provenienz festhalten. Einen Reproduktionslauf in CI gegen die gespeicherte Report-Prüfsumme prüfen.

**Abnahmekriterien:**

- Gleicher Code, gleiche Konfiguration und gleiche Seeds erzeugen denselben Report.
- Abweichungen brechen den CI-Lauf.
- Läufe aus einem anderen Arbeitsverzeichnis verhalten sich definiert.

## Priorität 2: Testtiefe und Qualitätsnachweise

### P2.1 Grenzfallmatrix erweitern

Ergänzt werden Tests für negative Zeiten, nicht-monotone Zeiten, sehr große Zeitwerte, leere Agentenmengen, minimale und maximale Latenzen sowie Grenzwerte der Sicherheitsparameter.

### P2.2 Property-Tests für Fail-Closed-Verhalten ausbauen

Für jede Eingabevalidierung gilt: Jede nicht-finite, strukturell ungültige oder außerhalb der Modellgrenzen liegende Eingabe muss zu `FAIL_CLOSED`, `MODEL_INVALID` oder einer expliziten Validierungsfehlermeldung führen. Kein solcher Fall darf `PASS` erzeugen.

### P2.3 Coverage messen

Die dokumentierten Coverage-Ziele werden mit einem reproduzierbaren Werkzeug gemessen. Die Ergebnisse werden als CI-Artefakt veröffentlicht. Nicht erreichte Ziele werden als offene Arbeitspakete ausgewiesen.

## Priorität 3: Modell- und Benchmarkqualität

### P3.1 Szenariosemantik vervollständigen

Für `multiple_objects`, `byzantine_agent`, `clock_skew`, `message_reordering`, `partial_observation`, `sensor_dropout` und `stale_state` wird jeweils dokumentiert, welche reale Eigenschaft nur durch welchen Proxy angenähert wird.

### P3.2 Sensitivitätsanalyse erweitern

Die Benchmarkauswertung wird über die festen Seeds 1 bis 10 hinaus auf zusätzliche Seed-Sätze und Parameterbereiche erweitert. Strategieaussagen werden pro Szenario und nicht nur über globale Mittelwerte bewertet.

### P3.3 Statistische Auswertung ergänzen

Falls vergleichende Aussagen benötigt werden, werden gepaarte Tests, Korrektur multipler Vergleiche und Interaktionseffekte als separate Auswertung ergänzt. Der aktuelle Report bleibt deskriptiv.

## Priorität 4: Veröffentlichung und Governance

### P4.1 Veröffentlichungspaket vervollständigen

Manifest, SBOM, Report, Konfiguration, Julia-Version und Commit werden gemeinsam veröffentlicht. Das Manifest enthält jede Datei und ihren Hash.

### P4.2 Änderungs- und Freigabeprozess dokumentieren

Jede Änderung an Safety-Gates, Modellannahmen, Konfiguration, Szenarien oder Reportgeneratoren erhält einen Eintrag in `CHANGELOG.md` und eine erneute Test-/Report-Prüfung.

### P4.3 Freigabegrenzen sichtbar halten

README und Veröffentlichungsseite behalten den Hinweis, dass das Paket ein Offline-Forschungsbenchmark ist. Vor jeder praktischen Nutzung wären separate Standort-, Datenschutz-, Luftfahrt-, Cybersecurity- und Verantwortlichkeitsprüfungen erforderlich.

## Empfohlene Reihenfolge

1. JSON-/Konfigurationsvalidierung vereinheitlichen.
2. Unbekannte Szenarien und inkompatible Agentenzahlen ablehnen.
3. Neue Julia-Regressions- und Property-Tests hinzufügen.
4. CI mit `actionlint`, Reportprüfung und Artefakt-Upload vervollständigen.
5. Coverage messen und veröffentlichen.
6. Benchmark-Sensitivität und statistische Auswertung erweitern.
7. Manifest, SBOM und Provenienz als Veröffentlichungspaket einfrieren.

## Nächster technischer Meilenstein

Der nächste Meilenstein ist **M1 – deterministische Konfigurations- und Szenariohärtung**. Er ist erreicht, wenn P0.1 bis P0.3 implementiert sind, alle neuen Regressionstests bestehen, Julia-Test und Fuzz-Lauf weiterhin grün sind und ein unbekannter oder inkompatibler Eingang keinen Simulationslauf startet.
