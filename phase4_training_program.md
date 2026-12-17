# Phase 4 – Schulungs- und Kompetenzprogramm

**Status:** Trainingsrahmen zur Abstimmung mit Betreiber und zuständiger Behörde.
**Grundsatz:** Kompetenznachweis ist rollen- und operationsbezogen. Eine allgemeine Drohnenlizenz ersetzt nicht die vom SORA und der Genehmigung geforderte Einweisung.

## 1. Gemeinsame Basisschulung

Alle beteiligten Personen erhalten vor Einsatzbeginn eine dokumentierte Einführung in zivile Zweckbestimmung, No-go-Grenzen, menschliche Verantwortlichkeit, Stop-Kriterien, Datenschutz, Cybersecurity, Meldewege, Notfallkommunikation und das Operations Manual.

Pflichtinhalte:

- keine physische Interzeption, kein Rammen, Herden, Netzen oder Kontrollübernahme;
- Safety-States `PASS`, `REVIEW`, `MODEL_INVALID`, `COLLISION_POSSIBLE`, `FAIL_CLOSED`;
- `UNKNOWN`, Timeout und Sensorkonflikt sind keine Freigabe;
- Umgang mit Geozonen, temporären Beschränkungen und lokalen Weisungen;
- Schutz von Familien, Kindern, Unbeteiligten und kritischer Infrastruktur;
- keine Gesichtserkennung, biometrische Identifikation oder private Datenkopie;
- Umgang mit Cybersecurity- und Datenschutzvorfällen.

## 2. Fernpilot

Der Fernpilot wird für das konkrete UAS, die Betriebsart, Wettergrenzen, Kommunikationsarchitektur, Notverfahren, Start-/Landeplätze, Operation Volume und die genehmigten Mitigations geschult. Eine praktische Prüfung umfasst Normalbetrieb, Abbruch, C2-Verlust, GNSS-Abweichung, Akkuwarnung, schlechte Sicht, unerwartete Personen im Schutzbereich und sichere Landung/Rückkehr.

## 3. Safety Observer und Lagebildpersonal

Safety Observer werden in Luftraumbeobachtung, Geozonenprüfung, Abstandskontrolle, unabhängiger Plausibilisierung, Kommunikationsdisziplin und Stop-Authority geschult. Sie dürfen einen Start oder eine Fortsetzung stoppen und müssen eine Unsicherheit eskalieren, statt sie zu überbrücken.

## 4. Safety-/Systemoperator

Systemoperatoren üben Schema-/LLM-Gateway, Audit-Hashkette, Replay, Runtime-Monitor, Policy-Allowlist, Sensordivergenz, Incident-Erfassung und Change-Control. Sie erhalten keine Möglichkeit, per LLM, UI oder Konfigurationsdatei Safety-Grenzen oder Aktuatorpfade zu ändern.

## 5. Wartung und Cybersecurity

Wartungspersonal wird für Akku, Propeller, Sensoren, Firmware, Signaturen, Konfigurationsdigest, SBOM, sichere Updates, Rollback und Sperrung kompromittierter Geräte qualifiziert. Nach Wartung erfolgt eine dokumentierte Freigabe, nicht nur ein Funktionstest.

## 6. Einsatzleitung und Kommunikation

Einsatzleitung und Veranstalter lernen Warn- und Evakuierungsempfehlungen als menschliche Entscheidungshilfe einzuordnen. Geübt werden Meldungskette, Barrierefreiheit, verständliche Kommunikation, Fehlalarm, Abbruch, Feuerwehr/Rettungsdienst-Schnittstelle und Datenschutzfragen.

## 7. Prüfung und Wiederholung

Jede Rolle erhält Theorie-, Praxis- und Szenarioanteile. Die Akte enthält Identität, Version des Manuals, Trainer, Datum, Ergebnis, Einschränkungen und Ablaufdatum. Wiederholung erfolgt mindestens bei Genehmigungs-/Manualänderung, Rollenwechsel, sicherheitsrelevantem Vorfall, neuer UAS-/Firmwaregeneration oder festgestellter Kompetenzlücke.

## 8. Mindest-Szenarien für die Prüfung

1. normaler sicherer Ausgang;
2. unklare Geozone vor dem Start;
3. Sensorwiderspruch und `REVIEW`;
4. Z3-Timeout/`UNKNOWN`;
5. C2-Verlust;
6. GNSS-Sprung;
7. Akku-Reservewarnung;
8. unerwartete Personen im Betriebsvolumen;
9. Wetter-/Sichtüberschreitung;
10. Cybersecurity-Verdacht und sichere Stilllegung.

EASA beschreibt SORA als Grundlage für operative Grenzen, Trainingsziele und das Operations Manual; die konkrete Behörde kann zusätzliche Kompetenz- und Nachweisbedingungen festlegen. [1]

[1]: https://www.easa.europa.eu/en/domains/drones-air-mobility/operating-drone/specific-category-civil-drones/specific-operations-risk-assessment-sora "EASA Specific Operations Risk Assessment"
