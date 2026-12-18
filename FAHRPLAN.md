# Technischer Fahrplan 2026–2027

## Zweck und Zielbild

Die Plattform bleibt ein ziviler, passiver Forschungsbenchmark. Sie verarbeitet synthetische Szenarien, eingefrorene lokale Fixtures und reproduzierte Beobachtungen. Sie steuert keine Fluggeräte, löst keine öffentlichen Alarme aus und erzeugt keine Echtzeit-Evakuierungsanweisungen.

Der Fahrplan erweitert den bestehenden Python-/Julia-Benchmark in sechs Richtungen. Dazu gehören reproduzierbare Datenverträge, lokale Quellen- und Cache-Mechanismen, Hardware-Replay, Qualitäts- und Sicherheitsnachweise, verständliche Auswertungen sowie ein nachvollziehbarer Governance- und Veröffentlichungsprozess.

Eine technische oder praktische Freigabe für Luftfahrt, Überwachung, Einsatzführung oder Personenschutz ist kein Ziel dieses Fahrplans.

## Aktueller Stand nach Commit `7002b7b`

Die Geo-Observation-Verträge, fünf synthetische Fallstudien, das read-only STAC-Metadatenmodell, die M5Stack-GO-NDJSON-Brücke, der metadata-only Open-Data-Katalog und der content-addressed Offline-Cache sind umgesetzt und nach `origin/main` gepusht.

Der lokale Nachweis umfasst 473 bestandene Python-Tests, zwei Subtests, den Release-Check, die deterministische SBOM-Prüfung, die Manifestprüfung, Bytecode-Kompilierung und `git diff --check`. Julia- und Remote-CI-Nachweise sind für den jeweiligen Umgebungslauf auszuführen.

## Leitprinzipien

1. **Offline zuerst:** Neue Datenpfade beginnen mit lokalen Fixtures und einem reproduzierbaren Replay.
2. **Passiv und read-only:** Adapter lesen Metadaten oder lokale Beobachtungen. Sie schreiben keine Steuerbefehle.
3. **Fail-closed:** Fehlende, veraltete, manipulierte oder nicht ausreichend qualifizierte Eingaben blockieren den jeweiligen Nachweis.
4. **Provenienz sichtbar:** Quelle, Zeit, Lizenz, Attribution, Hash, Evidenzklasse und räumlicher Ausschnitt werden zusammengeführt.
5. **Keine Scheingenauigkeit:** Modellmetriken werden nicht als reale Sicherheits-, Reaktions- oder Flugmetriken ausgegeben.
6. **Menschliche Entscheidungshoheit:** Eine spätere Integrationsstufe darf keine automatische Einsatz-, Alarm- oder Evakuierungsentscheidung erzeugen.
7. **Kleine Schritte:** Jeder Meilenstein endet mit Tests, Dokumentation, Release-Gates und einem nachvollziehbaren Commit.

## Meilensteine und Prioritäten

### M0 – Release-Basis und Arbeitsdisziplin

**Ziel:** Jeder weitere Ausbau bleibt reproduzierbar und rückverfolgbar.

**Arbeit:**

- Repository- und Branch-Status vor jeder Änderung erfassen.
- Python-, Julia-, Schema-, SBOM- und Manifest-Gates getrennt ausführen.
- Commit- und Push-Freigaben strikt trennen.
- Changelog und Ausführungsbericht pro Arbeitspaket aktualisieren.
- Remote-CI-Ergebnisse nach einem freigegebenen Push dokumentieren.

**Abnahme:** Arbeitsbaum sauber, lokaler Prüfbericht vollständig, SBOM und Release-Manifest konsistent, Push erst nach ausdrücklicher Commit-Freigabe.

**Status:** Umgesetzt als Arbeitsweise; Remote-CI-Nachweis bleibt pro Commit offen.

### M1 – Einheitliche Konfigurations- und Szenariohärtung

**Ziel:** Python und Julia weisen dieselben ungültigen Eingaben mit derselben Semantik ab.

**Arbeit:**

- Gemeinsames JSON-Schema für Konfiguration und Szenario-IDs festlegen.
- Unbekannte Szenarien, falsche Typen und unbekannte sicherheitsrelevante Felder ablehnen.
- Agentenzahl, Failure-IDs, Zeitvektoren, Latenzen und Paketverluste vor dem Lauf validieren.
- Fehlercodes und betroffene Felder in Python und Julia normalisieren.
- Regressionen für Agentenzahlen von 1 bis 5 und kombinierte Failure-Injections ergänzen.

**Abnahme:** Kein ungültiger Eingang startet eine Simulation. Python und Julia liefern für dieselbe Testmatrix denselben Validierungsstatus.

**Priorität:** Hoch.

### M2 – Geo-Observation-Vertrag und Qualitätsprofile

**Ziel:** Jede lokale Beobachtung trägt einen prüfbaren Qualitäts- und Provenienzkontext.

**Arbeit:**

- GeoJSON-Observation-Vertrag versioniert halten.
- Profile für Sensor-, Raster-, Vektor-, Hotspot- und Infrastrukturbeobachtungen definieren.
- Freshness, räumliche Auflösung, Confidence, Quellenqualität und Bewölkung getrennt ausweisen.
- Widersprüchliche Beobachtungen als Konfliktmenge statt als stillen Mittelwert darstellen.
- Observation-IDs, Quell-Hashes und Ableitungsschritte deterministisch machen.

**Abnahme:** Jede Beobachtung ist schema-validiert, zeitlich und räumlich eingeordnet und einer Evidenzklasse zugeordnet.

**Status:** Basis umgesetzt; spezialisierte Qualitätsprofile sind nächste Ausbaustufe.

### M3 – Lokaler Datenkatalog und Offline-Cache

**Ziel:** Satelliten- und Open-Data-Quellen lokal, klein und reproduzierbar nutzbar machen.

**Arbeit:**

- Katalogeinträge für Sentinel, NASA FIRMS, Copernicus DEM/EMS und OpenStreetMap pflegen.
- Keine Live-Feeds in Test- oder Replaypfade einbauen.
- Content-addressed Speicherung, atomare Writes, Hash-/Größenprüfung und Staleness-Gates beibehalten.
- Cache-Namespaces nach Dataset, Region, Zeitfenster und Lizenz trennen.
- Manifestfelder für Quelle, Lizenz, Attribution, Zeitraum, Ausschnitt und Evidenzklasse vollständig halten.
- Kleine synthetische oder lizenzgeprüfte Fixtures mit sichtbarer Attribution ergänzen.
- Einen deterministischen Cache-Verifikationsbericht als JSON-Artefakt erzeugen.

**Abnahme:** Ein Offline-Replay ist ohne Netzwerk reproduzierbar. Manipulierte, fehlende, veraltete oder lizenzseitig unvollständige Artefakte erzeugen keinen `PASS`-Status.

**Status:** Grundfunktion umgesetzt und gepusht; Fixture-Breite und Qualitätsprofile offen.

### M4 – Adapter-SDK und Beobachtungsfusion

**Ziel:** Neue Quellen können integriert werden, ohne den Safety-Core oder die Simulation direkt zu verändern.

**Arbeit:**

- Einheitliches read-only Adapter-Interface für lokale Dateien, STAC-Metadaten und tabellarische Fixtures definieren.
- Adapter-Output auf Geo-Observation normalisieren.
- Zeit-, Raum- und Auflösungsfilter als explizite Parameter validieren.
- Fusion nur als nachvollziehbare Ableitung mit Einzelbeobachtungen, Gewichten und Konfliktmarkierungen implementieren.
- Keine automatische Wahrheitshierarchie aus Quelle oder Sensorstatus ableiten.

**Abnahme:** Jeder Adapter erzeugt denselben kanonischen Output bei identischem Fixture. Falsche Zeiträume, Geometrien, Medientypen oder Lizenzen werden abgewiesen.

**Priorität:** Hoch.

### M5 – M5Stack-GO-Replay und Hardware-Nachweis

**Ziel:** Hardwaredaten lokal prüfen, replayen und in den Beobachtungsvertrag überführen.

**Arbeit:**

- NDJSON-Transportvertrag mit Sequenznummer, Zeitstempel, Messwerten und Gerätemetadaten stabilisieren.
- Replay bei Lücken, Duplikaten, falscher Reihenfolge und nicht-finiten Werten fail-closed behandeln.
- Kalibrierungsmetadaten und Einheiten zwingend übertragen.
- Sensorprofile für Temperatur, Bewegung, Position und optionale Umweltsensoren getrennt halten.
- Hardware-Firmware, Rohdaten und abgeleitete Observation als getrennte Evidenzstufen speichern.
- Keine Fernsteuerung, Aktuatorbefehle oder Echtzeit-Übertragung in den Vertrag aufnehmen.

**Abnahme:** Ein gespeichertes Log erzeugt deterministisch dieselben Observations. Fehlerhafte Sequenzen werden vollständig diagnostiziert und nicht still repariert.

**Status:** Transportneutraler Basisweg umgesetzt; echte Geräteprofile und Kalibrierungsfixtures offen.

### M6 – Testtiefe, Property-Tests und Skalierung

**Ziel:** Fehlergrenzen und Ressourcenverhalten werden messbar.

**Arbeit:**

- Property-Tests für JSON, Geometrien, Zeit, Hashes, Pfade und Cache-Manifeste erweitern.
- Fuzzing für NDJSON-Replay, Adapterparameter und Konfliktfusion ergänzen.
- Speicher-, Queue-, Laufzeit- und Objektzahlprofile mit festen Budgets messen.
- Backpressure und Abbruchverhalten bei großen lokalen Fixture-Sätzen prüfen.
- Mutation-Survivors und Timeout-/Skalierungsfälle klassifizieren.
- p50/p95/p99 nur als Entwicklungskennzahlen dokumentieren.

**Abnahme:** Jede gemessene Grenze hat ein Profil, ein Budget, ein reproduzierbares Kommando und eine dokumentierte Interpretation.

**Priorität:** Hoch.

### M7 – Statistik und wissenschaftliche Auswertung

**Ziel:** Benchmarkaussagen werden über deskriptive Einzelwerte hinaus nachvollziehbar.

**Arbeit:**

- Seed-Sätze und Parameter-Sweeps versionieren.
- Ergebnisse pro Szenario und Strategie auswerten, nicht nur global mitteln.
- Gepaarte Vergleiche, Interaktionseffekte und Korrektur multipler Vergleiche ergänzen.
- Sensitivität gegenüber Freshness, Confidence, Paketverlust und Latenz ausweisen.
- Unterschiede zwischen synthetischen und extern abgeleiteten Fixtures sichtbar halten.
- Negative oder uneindeutige Resultate unverändert veröffentlichen.

**Abnahme:** Jede vergleichende Aussage verweist auf Seed-Satz, Parameter, statistisches Verfahren und Rohartefakt.

**Priorität:** Mittel.

### M8 – Observability, Reports und Reviewbarkeit

**Ziel:** Nutzer können jeden Ergebniswert bis zur Eingabe zurückverfolgen.

**Arbeit:**

- Report um Cache-Status, Observation-IDs, Qualitätsprofile und Ableitungsketten erweitern.
- Maschinenlesbare Decision-Codes von Präsentationstexten trennen.
- HTML-/JSON-Reports mit Filterung nach Szenario, Quelle, Evidenzklasse und Fehlerstatus ergänzen.
- Ein kompakter lokaler Diagnosebericht für CI-Fehler erstellen.
- Dokumentationsseiten für Begriffe, Beispielabläufe und bekannte Fehlermuster pflegen.

**Abnahme:** Ein Report enthält Codeversion, Konfigurationshash, Seed-Liste, Fixture-Hashes, Teststatus und offene Gates.

**Priorität:** Mittel.

### M9 – Governance, Datenschutz und Lizenzierung

**Ziel:** Die Nutzung lokaler Daten bleibt rechtlich und organisatorisch nachvollziehbar.

**Arbeit:**

- Lizenz- und Attributionseinträge je Dataset prüfen.
- ODbL-, NASA-, Copernicus- und synthetische Inhalte getrennt kennzeichnen.
- Keine personenbezogenen Rohdaten in Fixtures aufnehmen.
- Datenminimierung, Löschfristen und Zweckbindung für spätere lokale Testdaten dokumentieren.
- Threat Model für Prompt Injection, manipulierte Metadaten, bösartige Fixtures und Supply-Chain-Änderungen ergänzen.
- Vier getrennte Reviews vor einer erweiterten Veröffentlichung einplanen: technisch, Safety/Threat Model, Datenschutz/Governance und Lizenz.

**Abnahme:** Jede veröffentlichte Fixture hat Lizenz, Attribution, Herkunft, Prüfdatum und zulässigen Nutzungszweck.

**Priorität:** Hoch vor jeder Ausweitung der Datenbasis.

### M10 – Optionale Integrationsschicht ohne operative Steuerung

**Ziel:** Ergebnisse können in sichere Forschungstools exportiert werden, ohne operative Kontrolle einzuführen.

**Arbeit:**

- Read-only-Exports für GIS, Notebook-Auswertung und statische Reports anbieten.
- Human-in-the-loop-Bestätigung als expliziten Prozessschritt modellieren.
- Unsichere oder veraltete Daten sichtbar blockieren.
- Exportformate mit Provenienz, Lizenz und Evidenzklasse anreichern.
- Keine API für Flugsteuerung, Drohnenkommandos, öffentliche Alarmierung oder Echtzeit-Evakuierung bereitstellen.

**Abnahme:** Exporte sind offline prüfbar und enthalten keine Aktuator-, Einsatz- oder Alarmbefehle.

**Priorität:** Niedrig bis mittel; erst nach M6 und M9.

## Reihenfolge der nächsten drei lokalen Arbeitspakete

### Paket A – Cache- und Fixture-Ausbau

Zuerst werden zwei bis vier kleine, lizenzseitig geklärte Fixtures pro Datentyp ergänzt. Danach folgen Dataset-/Regions-Namespaces und ein deterministischer Verifikationsbericht. Der Umfang bleibt klein genug, damit jeder Hash und jede Attribution manuell geprüft werden kann.

### Paket B – Adapter- und Qualitätsprofile

Danach werden Adapterausgaben auf gemeinsame Qualitätsprofile abgebildet. Das Paket ergänzt Konfliktmarkierungen, Zeit-/Raumfilter und Regressionen für veraltete oder widersprüchliche Beobachtungen.

### Paket C – Testtiefe und Auswertung

Anschließend folgen Fuzzing des Replaypfads, Ressourcengrenzen, Sensitivitätsläufe und die Erweiterung der Reports um Observation- und Cache-Provenienz.

## Nicht in den nächsten Ausbaustufen

Nicht vorgesehen sind Live-Satellitenfeeds, automatische Alarmierung, direkte Drohnen- oder Flugsteuerung, Echtzeit-Evakuierungsanweisungen, verdeckte Überwachung, biometrische Identifikation und autonome Einsatzentscheidungen.

Auch ein späterer Anschluss an externe Systeme würde zunächst nur als read-only Export mit menschlicher Freigabe, lokaler Provenienzprüfung und klarer Rückfalllogik betrachtet.

## Release- und Push-Gate für jedes Arbeitspaket

Vor einem Commit werden die betroffenen Tests, der vollständige Python-Testlauf, Schema- und Release-Checks, SBOM, Release-Manifest, Bytecode-Kompilierung und `git diff --check` ausgeführt. Der Commit wird erst danach lokal erstellt.

Ein Push nach `origin/main` erfolgt nur nach ausdrücklicher Freigabe für den konkreten Commit. Der Push wird anschließend mit `git ls-remote` verifiziert. Der Ausführungsbericht dokumentiert Testzahl, offene Gates, Remote-CI-Status und verbleibende Reviews.

## Abnahmestufen

| Stufe | Aussage | Erforderlicher Nachweis |
|---|---|---|
| A – lokal reproduzierbar | Das Paket läuft im vorgesehenen Offline-Setup | Lokale Tests, Replay und Hashprüfung |
| B – CI-reproduzierbar | Der Commit läuft im GitHub-Workflow | Grüner Remote-CI-Lauf mit Artefakten |
| C – fachlich reviewt | Annahmen und Quellen wurden unabhängig geprüft | Technischer, Safety-, Datenschutz- und Lizenzreview |
| D – veröffentlichungsfähig | Dokumentation und Provenienz sind vollständig | Freigegebenes Manifest, SBOM, Changelog und Reviewprotokoll |

Der aktuelle Cache-Commit befindet sich für die implementierten lokalen Features auf Stufe A. Stufe B und die unabhängigen Reviews bleiben je Release separat nachzuweisen.
