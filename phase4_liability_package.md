# Phase 4 – Haftungs-, Versicherungs- und Beweispaket

**Status:** Arbeitsfassung für Legal, Betreiber, Hersteller, Integrator und Versicherer. Keine individuelle Rechtsberatung.

## 1. Rollenbezogene Haftungsmatrix

| Rolle | Typische Verantwortung | Nachweis/Vertrag |
|---|---|---|
| Hersteller UAS | Konstruktion, Konformität, Warnungen, Firmware | technische Akte, CE-/Konformitätsunterlagen |
| Software-/Safety-Integrator | Integration, Safety Kernel, Konfiguration, Updates | Traceability, Release- und Testakte |
| LLM-/Modellanbieter | Modellbedingungen, bekannte Einschränkungen, Lieferkette | Modellkarte, Lizenz-/Liefervertrag |
| Betreiber | rechtmäßige Operation, SORA-Auflagen, Personal, Records | Genehmigung, Operations Manual, Logs |
| Veranstalter/Standort | Auftrag, Flächen, Crowd-/Notfallkoordination | Betreibervertrag, Standortfreigabe |
| Fernpilot | fachgerechte Durchführung und Abbruch | Kompetenzakte, Schichtprotokoll |
| Wartungsdienst | ordnungsgemäße Wartung und Freigabe | Wartungsbuch, Qualifikation |
| Datenschutzverantwortlicher | Rechtsgrundlage, DPIA, Information, Löschung | Datenschutzakte |

## 2. Vertragsklauseln, die geklärt werden müssen

- eindeutiger ziviler Zweck und Ausschluss physischer Intervention;
- genaue Systemgrenzen: Empfehlung versus Flugsteuerung;
- genehmigte Standorte, Zeiten, Höhen und UAS;
- Verantwortlichkeit für Geozonen- und Wetterprüfung;
- Stop-Authority und Notfallentscheidungen;
- Wartungs-, Update-, Patch- und Schwachstellenpflichten;
- Datenrollen nach DSGVO, Auftragsverarbeitung und Löschung;
- Audit-, Log- und Beweismittelzugriff;
- Änderungsmanagement und Freigaben;
- Incident-, Near-Miss- und Behördenmeldung;
- Haftungsgrenzen, Freistellungen, Rückruf und Versicherungsnachweis;
- Unterauftragnehmer, Cloud-/LLM-Datenflüsse und Unterauftragsketten;
- Beendigung, Datenrückgabe und sichere Löschung.

## 3. Versicherungsprüfung

Vor Pilotbetrieb sind mindestens Betriebshaftpflicht, Luftfahrthaftpflicht beziehungsweise die national erforderliche Drohnenversicherung, Produkthaftpflicht, Cyberversicherung und gegebenenfalls Veranstalter-/Berufshaftung zu prüfen. Deckung muss ausdrücklich das konkrete UAS, den Standort, die Betriebsart, Personen-/Sachschäden, Datenschutz-/Cyberereignisse und genehmigte Nacht-/BVLOS-/Spezialbedingungen abbilden.

## 4. Beweispaket

Für jede Operation wird eine unveränderliche, zeitlich konsistente Akte gehalten:

- Genehmigung und genehmigte Version des Operations Manual;
- SORA-/PDRA-Referenz und Mitigations;
- Geozonen- und Standortprüfung mit Quelle, Abrufzeit und Hash;
- UAS-/Firmware-/Konfigurationsidentität;
- Personal- und Kompetenznachweise;
- Wetter-, Sicht- und Kommunikationsstatus;
- Safety-Engine-, Modell- und Policyversion;
- Safety-States, Auditkette und relevante Replays;
- Vorfälle, Near Misses, Stop- und Wiederanlaufentscheidungen;
- Wartung, Akku- und Ersatzteilstatus;
- Datenschutz- und Zugriffsnachweise;
- nachträgliche Änderungssperre und Aufbewahrungsklasse.

## 5. Fehler- und Kausalitätsabgrenzung

Die technische Dokumentation muss klar zeigen, ob ein Ergebnis aus Sensorik, Modellannahme, LLM-Szenario, Safety Engine, Bedienung, Geozone, UAS-Hardware, Funk/C2, Wartung oder Einsatzorganisation stammt. `PASS` darf nur als Ergebnis innerhalb dokumentierter Modellgrenzen verstanden werden; er ist keine Garantie realer Kollisionsfreiheit.

Die Produkthaftungsrichtlinie (EU) 2024/2853 und nationales Haftungsrecht sind mit den konkreten Produktrollen und dem Inverkehrbringen abzugleichen. Für eine Genehmigung nach Regulation (EU) 2019/947 muss der Betreiber außerdem die anwendbaren Regeln zu Privatsphäre, Datenschutz, Haftung, Versicherung, Security und Umwelt bestätigen. [1] [2]

[1]: https://eur-lex.europa.eu/eli/reg_impl/2019/947/oj/eng "Commission Implementing Regulation (EU) 2019/947"
[2]: https://eur-lex.europa.eu/eli/dir/2024/2853/oj/eng "Directive (EU) 2024/2853 on liability for defective products"
