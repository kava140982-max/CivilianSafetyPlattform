# Phase 2 – DPIA-Arbeitsstruktur

**Status:** Arbeitsstruktur, keine abgeschlossene Datenschutz-Folgenabschätzung.
**Datenmodus der aktuellen Phase:** synthetische Szenarien, keine Personenbilder, keine biometrischen Merkmale.

## 1. Verarbeitung und Zweck

Der Prototyp verarbeitet synthetische Zustände von Luftobjekten, Unsicherheitsdaten, Geozonen und aggregierte Crowd-Zonen. Zweck ist die technische Prüfung passiver Beobachtung, Safety-Gates, Warnvorbereitung und Evakuierungsempfehlungen.

Eine Verarbeitung zur Identifizierung, Bewertung oder Verfolgung einzelner Personen ist ausgeschlossen.

## 2. Datenkategorien

| Kategorie | Phase 2 | Späterer Realbetrieb |
|---|---|---|
| synthetische Trackdaten | erlaubt | weiterhin bevorzugt |
| aggregierte Dichte-/Zonendaten | erlaubt | nur zweckgebunden |
| Rohbilder/Video | verboten | gesonderte DPIA und lokale Verarbeitung erforderlich |
| Gesichter/Biometrie | verboten | nicht vorgesehen |
| Kennzeichen/Audio | verboten | nicht vorgesehen |
| LLM-Prompts | nur synthetisch | personenbezogene Inhalte technisch blockieren |
| Auditdaten | minimiert | Retention, Zugriff und Rechtsgrundlage festlegen |

## 3. Datenschutz durch Technikgestaltung

Der Privacy-Filter arbeitet mit einer Allowlist für minimale Ereignisfelder: `event_id`, Zeitstempel, Zone, Risikostatus, Vertrauensband, Sensorqualitätsband, Reviewpflicht und Aufbewahrungsklasse. Rohmedien, Personen-IDs, biometrische Templates, Kennzeichen, Audio und individuelle GPS-Tracks werden verworfen.

## 4. Vorbedingungen für reale Tests

Vor einer realen Kamera-, Tracking- oder Cloud-Verarbeitung müssen Verantwortlicher, Rechtsgrundlage, Zweck, Empfänger, Aufbewahrungsdauer, Betroffeneninformation, Auftragsverarbeitung, Zugriffskonzept, Löschtest und Betroffenenrechte dokumentiert sein. Die zuständige Datenschutzaufsicht und der Datenschutzbeauftragte sind entsprechend der konkreten Risikobewertung einzubeziehen.

## 5. Risiko- und Maßnahmenregister

| Risiko | Bewertung | Maßnahme | Nachweis |
|---|---|---|---|
| Re-Identifizierung | hoch | keine biometrischen Features; lokale Aggregation | Privacy-Test |
| Überwachung einzelner Familien | hoch | keine Personen-IDs; Zonenaggregation | Schema-/Payload-Test |
| LLM-Datenabfluss | hoch | Redaction und synthetischer Testmodus | Gateway-Test |
| zu lange Speicherung | mittel/hoch | Retention-Klassen und Löschjob vor Pilot | Löschtest |
| unberechtigter Zugriff | hoch | Rollen, Audit, später mTLS/Device Identity | Zugriffstest |

## 6. Freigabestatus

Die DPIA ist in Phase 2 **nicht abgeschlossen**, weil Mitgliedstaat, Standort, Betreiberrolle, Sensorik und konkrete Datenflüsse noch fehlen. Der aktuelle Prototyp ist bis dahin auf den Datenschutzmodus ohne Personenbezug beschränkt.
