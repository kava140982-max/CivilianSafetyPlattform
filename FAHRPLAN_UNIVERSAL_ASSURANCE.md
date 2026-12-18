# Fahrplan: Universal Assurance Architecture

## Leitentscheidung

Die CivilianSafetyPlattform wird als domänenübergreifende Simulations-, Test-, Verifikations- und Assurance-Plattform weiterentwickelt. Der vorhandene Civilian-Safety-Benchmark bleibt ein Referenzmodul. Er wird nicht zum Beleg einer allgemeinen Sicherheits- oder Einsatzfreigabe umgedeutet.

Die Architektur trennt drei Aussagen:

1. **Technische Fähigkeit:** Eine Komponente kann einen definierten Ablauf ausführen.
2. **Prüfnachweis:** Ein konkreter Lauf hat definierte Prüfbedingungen erfüllt.
3. **Externe Bestätigung:** Eine unabhängige Stelle hat ausgewählte Aussagen nachvollzogen.

Nur die erste Aussage entsteht durch Implementierung. Die zweite erfordert ein reproduzierbares Evidence Bundle. Die dritte kann nicht durch das Repository selbst erteilt werden.

## Zielarchitektur

```text
Universal Assurance Core
├── Identity and module registry
├── Orchestration and capability policy
├── Scenario contract and versioning
├── Failure injection
├── Adversarial and mutation execution
├── Verification and invariant evaluation
├── Benchmark and comparison
├── Evidence and audit
└── External evaluator interface

Domain adapters
├── CivilianSafety reference module
├── Energy
├── Robotics
├── Multi-agent AI
├── Traffic
├── Industry 4.0
├── Distributed IT
├── Infrastructure
└── Custom
```

Ein Fachmodul liefert Ergebnisse. Es darf weder seine eigenen Berechtigungen erweitern noch den Erfolg seiner eigenen Prüfung bestätigen. Der Core validiert Manifest, Fähigkeiten, Eingaben, Ausgaben und Provenienz.

## Ausgangslage am 18.12.2026

| Bereich | Stand | Konsequenz |
|---|---|---|
| Python-Sicherheits- und Regressionstests | 399 Tests und 2 Subtests bestanden | Baseline ist lokal reproduzierbar |
| LLM-Control-/Policy-Fuzzing | 1.500 generierte Fälle bestanden | Gateway- und Schema-Grenzen sind als Regressionen verankert |
| Julia-CI | Workflow mit Julia 1.10, Tests, Fuzzing, Replay und Artefakten vorhanden | echter Remote-CI-Lauf bleibt der Nachweis |
| Julia lokal | Runtime in dieser Sandbox nicht verfügbar | Julia-Gate lokal: `NOT TESTED` |
| SBOM/Release-Checks | lokal bestanden | Integrität und Format sind geprüft, keine Zertifizierung |
| Externe Prüfung | nicht vorhanden | G2/G3 bleiben blockiert |
| Domänenadapter | Civilian-Safety-Referenzmodul | Universalität noch nicht nachgewiesen |
| Evidence Bundle | mehrere Einzelartefakte vorhanden | ein versioniertes Gesamtformat fehlt |
| Unabhängiger Evaluator | nicht vorhanden | AP09 ist offen |

## Freigabestatus

Der aktuelle Stand ist höchstens **G1 – reproduzierbarer Forschungsstand**, wenn ein vollständiger CI-Lauf mit Python und Julia vorliegt. Ohne ausgeführten Julia-CI-Lauf bleibt der Nachweis unvollständig.

G2 und G3 bleiben blockiert, bis unabhängige technische, Safety-, Datenschutz- und Verantwortlichkeitsprüfungen durchgeführt wurden. Kein Meilenstein dieses Fahrplans erteilt eine reale Betriebs-, Überwachungs-, Verkehrs-, Robotik- oder Eingriffserlaubnis.

## Priorisierte Arbeitspakete

### AP01 – Core-Verträge, Identität und Capability Policy

**Ziel:** Ein unbekanntes oder unautorisiertes Modul kann keinen Prüf- oder Ausführungspfad öffnen.

**Umsetzung:**

- `module-manifest/1.0` als JSON-Schema definieren.
- Manifestfelder für Modul-ID, Version, Domäne, Fähigkeiten, Eingaben, Ausgaben, Laufzeit und Prüfsummen festlegen.
- Capability-Allowlist mit Default-Deny einführen.
- Modulregistrierung von Modulausführung trennen.
- Versions- und Kompatibilitätsprüfung vor dem Start erzwingen.
- Modulfehler als strukturierte, nicht eskalierende Ergebnisse behandeln.
- Alle Modulaufrufe mit Run-ID, Manifest-Hash und Policy-Version protokollieren.

**Abnahmekriterien:**

- Unbekannte Modul-ID wird vor der Ausführung abgewiesen.
- Nicht angeforderte Capability wird abgewiesen.
- Ein Modul kann weder Core-Policy noch Prüfergebnis überschreiben.
- Manifest und tatsächliche Ausgabe werden gegen denselben Vertrag geprüft.
- Fuzzing deckt fehlende, zusätzliche, doppelte und falsch typisierte Manifestfelder ab.

**Abhängigkeit:** keine. Dies ist das nächste Implementierungsinkrement.

### AP02 – Versionierter Universal Scenario Contract

**Ziel:** Szenarien aus verschiedenen Domänen werden über einen gemeinsamen, versionierten Vertrag verarbeitet.

**Zielschema:**

```json
{
  "scenario_id": "domain-neutral-001",
  "domain": "custom",
  "version": "1.0",
  "agents": [],
  "environment": {},
  "constraints": [],
  "fault_model": {},
  "invariants": [],
  "expected_outcomes": []
}
```

**Umsetzung:**

- Schema mit `additionalProperties: false` und klaren Größenlimits veröffentlichen.
- Agenten, Ereignisse, Zustandsübergänge und Zeitachse typisieren.
- Szenarioversion von Modulversion und Run-Version trennen.
- Seeds, Wiederholungen und deterministische Zufallsquellen festlegen.
- Unbekannte Domänen und Szenariotypen kontrolliert ablehnen.

**Abnahmekriterien:**

- Gleicher Vertrag erzeugt bei gleichem Seed denselben normalisierten Szenariostrom.
- Unbekannte Felder, ungültige Zeitfolgen und übergroße Eingaben werden abgewiesen.
- Der Civilian-Safety-Adapter kann ein Szenario in dieses Format überführen.
- Eine Schemaänderung erfordert eine neue Vertragsversion.

### AP03 – Universal Failure Injection

**Ziel:** Einzelne Fehler und reproduzierbare Fehlerkombinationen werden als Daten modelliert.

**Erste Fehlerklassen:**

| Klasse | Beispiele |
|---|---|
| Netzwerk | Paketverlust, Latenz, Partition, Wiederholung |
| Agenten | Ausfall, Verzögerung, widersprüchliche Antwort, Byzantine-Verhalten |
| Daten | Veraltet, manipuliert, inkonsistent, nicht-finit |
| Zeit | Timeout, Clock-Skew, Reihenfolgefehler |
| Ressourcen | begrenzte Queue, CPU-/Speicherbudget, Abbruch |
| Schnittstelle | Schemaabweichung, unbekannter Status, abgeschnittene Antwort |

**Abnahmekriterien:**

- Jede Injection besitzt ID, Parameter, Seed und erwartete Wirkung.
- Kombinationen sind serialisierbar und wiederholbar.
- Jede Injection endet in `PASS`, `FAIL`, `REVIEW`, `UNKNOWN` oder `NOT_APPLICABLE`.
- Ressourcenüberschreitungen werden abgebrochen und als Evidence erfasst.
- Fehler werden nicht still in Normalbetrieb umgewandelt.

### AP04 – Adversarial und Mutation Testing

**Ziel:** Testorakel und Sicherheitsgrenzen werden gegen Implementierungs-, Logik- und Verhaltensmutationen geprüft.

**Ebenen:**

1. Code-Mutationen in Validierung, Zustandslogik und Serialisierung.
2. Logik-Mutationen an Schwellenwerten, Statusübergängen und Invarianten.
3. Verhaltensmutationen durch fehlerhafte oder manipulative Agenten.

**Umsetzung:**

- Mutation Score pro Modul und Gate ausweisen.
- Survivor mit Reachability-, Äquivalenz- und Aussagekraft-Klassifikation versehen.
- Jeden relevanten behobenen Survivor als Regressionstest übernehmen.
- Mutationskombinationen zunächst auf kleine, deterministische Szenarien begrenzen.
- Fuzzing- und Mutationsergebnisse in dasselbe Evidence-Format schreiben.

**Freigaberegel:** 100 Prozent Mutation Score ist kein allgemeiner Sicherheitsnachweis. Ungeklärte kritische Survivor blockieren die jeweilige Modulfreigabe.

### AP05 – Universal Verification Engine

**Ziel:** Prüfbedingungen werden unabhängig vom Simulationsmodul bewertet.

**Prüfobjekte:**

- Invarianten und Sicherheitsbedingungen
- Zustands- und Zeitkonsistenz
- Ressourcenlimits
- Schnittstellenverträge
- Fehler- und Wiederherstellungsverhalten
- Reproduzierbarkeit und Provenienz

**Statusmodell:**

| Status | Bedeutung |
|---|---|
| `PASS` | Bedingung unter den dokumentierten Annahmen erfüllt |
| `FAIL` | Bedingung verletzt |
| `REVIEW` | menschliche oder fachliche Prüfung erforderlich |
| `UNKNOWN` | keine ausreichende Aussage möglich |
| `NOT_APPLICABLE` | Bedingung für diesen Lauf nicht relevant |

`PASS` darf nie aus `UNKNOWN`, Timeout oder fehlender Evidence abgeleitet werden.

**Abnahmekriterien:**

- Verification Engine liest ein unveränderliches Run-Ergebnis.
- Prüfregeln liegen außerhalb des geprüften Moduls.
- Jede Entscheidung nennt Regel-ID, Eingabe-Hash, Ergebnis und Annahmen.
- Ein absichtlich beschädigtes Ergebnis wird abgewiesen.

### AP06 – Cross-Domain Adapter Contract

**Ziel:** Die Universalität wird mit mindestens drei vollständig integrierten, synthetischen Domänen nachgewiesen.

**Reihenfolge:**

1. Civilian-Safety als Referenzadapter stabilisieren.
2. Distributed-IT-Adapter für Partition, Latenz und Replay bauen.
3. Multi-Agent-Adapter für widersprüchliche Entscheidungen und Agentenausfälle bauen.
4. Eine vierte Domäne erst nach den ersten drei hinzufügen.

Jeder Adapter erhält ein eigenes Manifest, eigene Szenarien und eigene Invarianten. Der Core bleibt domänenneutral.

**Abnahmekriterien:**

- Drei Adapter laufen ohne Core-Sonderfälle.
- Gleiche Failure- und Verification-Schnittstellen funktionieren in allen drei Domänen.
- Domänenspezifische Metriken werden nicht als globale Rangliste verglichen.
- Nicht vergleichbare Metriken werden als `NOT_APPLICABLE` ausgewiesen.

### AP07 – Benchmark und Vergleich

**Ziel:** Ergebnisse werden innerhalb vergleichbarer Prüfbedingungen ausgewertet.

**Umsetzung:**

- Baseline, Seed-Satz, Parameter, Wiederholungen und Runnerprofil einfrieren.
- Deskriptive Kennzahlen, Streuung und Ausreißer erfassen.
- Konfidenzintervalle nur bei passender Stichproben- und Modellannahme verwenden.
- Ressourcenverbrauch und Laufzeit separat von Safety-Ergebnissen ausweisen.
- Keine globale Rangliste aus nicht vergleichbaren Domänenmetriken erzeugen.

**Abnahmekriterien:**

- Zwei identische Läufe erzeugen identische Rohdaten oder dokumentierte Nichtdeterminismus-Evidence.
- Jede aggregierte Kennzahl verweist auf konkrete Runs.
- Ausreißer werden nicht still entfernt.
- Ein Benchmark kann mit festem Seed-Satz reproduziert werden.

### AP08 – Evidence und Audit Engine

**Ziel:** Jeder Prüfablauf erzeugt ein unabhängiges, maschinenlesbares Evidence Bundle.

**Mindestinhalt:**

- Quellcommit und Tree-Hash
- Modulmanifest und Modulversionen
- Abhängigkeiten und Laufzeitumgebung
- OS, Runnerprofil und Julia-/Python-Version
- Konfiguration, Szenario, Seed und Zufallsparameter
- Eingabe- und Ausgabe-Hashes
- Logs, Testresultate und Fehlerberichte
- Mutation-, Fuzzing- und Abweichungsdaten
- bekannte Einschränkungen
- verkettete Audit-Einträge
- SBOM und Release-Manifest

**Abnahmekriterien:**

- Bundle kann offline validiert werden.
- Jede Datei besitzt Hash und Rolle.
- Manipulation eines Bestandteils wird erkannt.
- Ein unabhängiger Validator kann das Bundle ohne Modulcode syntaktisch prüfen.
- Menschenlesbarer Bericht und JSON-Daten verweisen auf dieselbe Run-ID.

### AP09 – Unabhängiger Evaluator und Gegenprüfung

**Ziel:** Kritische Aussagen werden auf einem getrennten Prüfpfad bewertet.

**Ablauf:**

1. Modul erzeugt Ergebnis.
2. Ergebnis wird unveränderlich gespeichert.
3. Separater Evaluator liest nur den Vertrag.
4. Golden Vectors und Differentialtests prüfen ausgewählte Aussagen.
5. Abweichungen werden klassifiziert.
6. Ein Dritter kann den Lauf mit Commit, Seeds und Konfiguration wiederholen.

**Abnahmekriterien:**

- Mindestens eine kritische Prüffunktion existiert in unabhängiger Implementierung.
- Golden Vectors werden nicht vom geprüften Modul erzeugt.
- Abweichungen bleiben sichtbar und blockieren bei kritischer Einstufung.
- Evaluator kann ohne interne Mutable-State-Objekte des Moduls laufen.

### AP10 – External Examination Package

**Ziel:** Ein unabhängiger Prüfer erhält ein geschlossenes Übergabepaket.

**Inhalt:**

1. Systembeschreibung und Architektur
2. Modulverzeichnis und Schnittstellenverträge
3. Threat Model und Risikoanalyse
4. Testkatalog und Testorakel
5. Rohdaten, Logs und Testprotokolle
6. Mutation- und Fuzzingberichte
7. Build-, CI- und Release-Anleitung
8. SBOM, Lizenzinventar und Prüfsummen
9. offene Fehler, Survivor und Abweichungen
10. Grenzen der Aussage und nicht geprüfte Bereiche
11. externe Checklisten und unabhängige Ergebnisse

Das Paket darf keine Selbstaussage als externe Bestätigung darstellen.

## Umsetzungsphasen

### Phase 0 – Baseline einfrieren

**Ergebnis:** reproduzierbarer Ausgangspunkt.

- aktuellen Commit, SBOM und Testzahlen sichern
- Python- und Julia-Pfade getrennt ausweisen
- CI-Lauf mit Julia ausführen
- offene Mutation-Survivor und Abweichungen inventarisieren
- Run-ID- und Evidence-Konvention festlegen

**Gate:** keine unbekannten lokalen Änderungen; Baseline-Artefakte sind gehasht.

### Phase 1 – Core-Härtung

**Ergebnis:** kontrollierter Modulbetrieb.

- AP01 implementieren
- Manifest- und Capability-Schema veröffentlichen
- Registry mit Default-Deny bauen
- Core- und Modulfehler isolieren
- LLM-, Policy- und Szenariogrenzen in den zentralen Testlauf aufnehmen

**Gate:** unbekannte Module und Fähigkeiten starten keinen Lauf.

### Phase 2 – Prüfmaschinen

**Ergebnis:** domänenneutrale Prüfmethodik.

- AP02 bis AP05 implementieren
- Failure-Matrix und Kombinationen hinzufügen
- Verification Engine vom Modul entkoppeln
- Evidence-Basisformat einführen

**Gate:** jeder Lauf endet mit einem definierten Status und reproduzierbarer Evidence.

### Phase 3 – Drei Domänen

**Ergebnis:** Universalität ohne Core-Sonderfälle.

- Civilian-Safety, Distributed-IT und Multi-Agent-Adapter integrieren
- Cross-Domain-Failure- und Verification-Tests ausführen
- Benchmarkmetriken sauber trennen

**Gate:** drei Adapter bestehen denselben Core-Vertrag.

### Phase 4 – Evidence und Gegenprüfung

**Ergebnis:** unabhängige technische Nachvollziehbarkeit.

- AP08 und AP09 umsetzen
- Golden Vectors und Differentialtests bereitstellen
- Offline-Validator veröffentlichen
- Reproduktion aus einem frischen Arbeitsverzeichnis testen

**Gate:** unabhängiger Validator erkennt Manipulation und offene Abweichungen.

### Phase 5 – Externe Prüfbereitschaft

**Ergebnis:** Übergabepaket ohne vorweggenommene Zertifizierung.

- AP10 zusammenstellen
- offene Risiken priorisieren
- Prüferfragen und Reproduktionsanleitung beilegen
- externen Review beauftragen

**Gate:** Übergabepaket ist vollständig, prüfbar und benennt alle Grenzen.

## Nächste drei Sprints

### Sprint 1 – Registry und Manifest

- `schemas/module-manifest-1.0.schema.json` anlegen.
- Python-Manifest-Validator mit Default-Deny implementieren.
- Capability- und Versionsfehler als strukturierte Ergebnisse modellieren.
- 20 bis 30 Grenz- und Fuzztests ergänzen.
- CI um Manifestvalidierung und SBOM-Eintrag erweitern.

**Definition of Done:** unbekannte Module, Versionen, Fähigkeiten und Ausgabefelder werden vor Ausführung abgewiesen.

### Sprint 2 – Scenario Contract und Failure Injection

- `schemas/universal-scenario-1.0.schema.json` anlegen.
- Normalisierung mit Seed- und Zeitachsenprüfung implementieren.
- Failure-Injection-IDs und Kombinationen definieren.
- Civilian-Safety-Szenario auf den Universal Contract abbilden.
- Wiederholungstests mit festen Seeds und Fehlerkombinationen ausführen.

**Definition of Done:** ein Szenario kann ohne domänenspezifischen Core-Sonderfall validiert, wiederholt und als Evidence referenziert werden.

### Sprint 3 – Verification und Evidence Minimum

- `verification-result-1.0` definieren.
- unabhängigen Result-Validator implementieren.
- Evidence Bundle mit Manifest, Inputs, Outputs, Logs und Hashes erzeugen.
- beschädigte Bundles und fehlende Komponenten ablehnen.
- einen Golden Vector außerhalb des Simulationsmoduls pflegen.

**Definition of Done:** Ein Dritter kann ein Bundle syntaktisch und integritätsbezogen prüfen, ohne den Simulator auszuführen.

## Harte Freigaberegeln

- Kein unterdrückter Testfehler.
- Kein stillschweigend übersprungener Test.
- Kein unbekanntes Modul und keine unbekannte Capability im Ausführungspfad.
- Kein `PASS` aus `UNKNOWN`, Timeout oder fehlender Evidence.
- Keine ungeklärte kritische Sicherheitsabweichung.
- Keine nicht reproduzierbaren Release-Artefakte.
- Keine Selbstbestätigung externer Prüfergebnisse.
- Keine Vermischung von Simulationserfolg und realer Einsatzsicherheit.

## Arbeitsauftrag für den nächsten Entwicklungsdurchlauf

Der nächste konkrete Implementierungsschritt ist Sprint 1: Modulmanifest, Registry und Capability-Allowlist. Erst danach werden universelles Szenarioformat und Fehlerkombinationen darauf aufgesetzt. Die vorhandene Civilian-Safety-Logik bleibt währenddessen unverändert als Referenzadapter und wird durch den neuen Core-Vertrag geprüft, nicht in eine größere Einsatzbehauptung umgedeutet.
