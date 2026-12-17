# Phase 4 – Betreiberpflichten und Betriebsorganisation

**Status:** Behördenarbeitsfassung, keine Betriebsgenehmigung.
**Geltungsbereich:** ziviler passiver Safety-Monitoring-Betrieb mit eigenen Beobachtungs-UAS.

## 1. Rollen und Verantwortlichkeit

Der Betreiber trägt die Gesamtverantwortung für den Betrieb innerhalb der genehmigten Grenzen. Hersteller, Integrator, Fernpilot, Beobachter, Wartung, Veranstalter, Standortleitung und öffentliche Einsatzstellen erhalten schriftlich abgegrenzte Rollen. Keine LLM-Komponente und kein autonomer Softwareprozess wird als Betreiber, Fernpilot oder öffentliche Entscheidungsstelle behandelt.

| Rolle | Mindestaufgabe | Nachweis |
|---|---|---|
| UAS-Betreiber | Registrierung, Genehmigung, Operations Manual, Records, Meldungen | Betreiberakte |
| Accountable Manager | Ressourcen, Stop-Entscheidung, Behördenkontakt | Benennung |
| Safety Manager | Safety Case, SORA, Gefahrenregister, Gate Review | Safety-Akte |
| Fernpilot | Flugvorbereitung, Flugdurchführung, Abbruch und sichere Rückkehr | Kompetenz- und Schichtnachweis |
| Safety Observer | unabhängige Überwachung von Luftraum, Geozonen, Abstand und Systemzustand | Briefing-/Schichtprotokoll |
| Maintenance Manager | Wartungsprogramm, Freigabe nach Wartung, Ersatzteile | Wartungsbuch |
| Datenschutzverantwortliche/r | DPIA, Informationspflichten, Löschung, Betroffenenrechte | Datenschutzakte |
| Cybersecurity Owner | Schlüssel, Updates, Schwachstellen, Incident Response | Security-Akte |
| Einsatz-/Veranstaltungsleitung | menschliche Warn- und Evakuierungsentscheidung | Rollen- und Eskalationsplan |

## 2. Vor jedem Betrieb

Der Betreiber muss die aktuelle Genehmigung, das Operations Manual, die Standortfreigabe, die Geozonen, Wetter- und Sichtgrenzen, UAS- und Batteriestatus, Kommunikationsverbindungen, Remote-ID-/Identifikationsanforderungen, Notfallkontakte und Personalqualifikation prüfen. Jede Prüfung erhält Zeitpunkt, Datenquelle, Version und verantwortliche Person.

Der Betrieb startet nicht, wenn eine Geozone, Genehmigungsbedingung, Höhenbegrenzung, Notlandefläche, Kommunikationsverbindung oder Safety-Komponente nicht verlässlich verifiziert ist.

## 3. Während des Betriebs

Der Betreiber hält die genehmigte Operation Volume, Höhen-, Geschwindigkeits-, Wetter-, Sicht- und Abstandsgrenzen ein. Der Fernpilot kann jederzeit abbrechen oder eine sichere Rückkehr/Landung einleiten. Der Safety Observer darf den Start oder die Fortsetzung stoppen.

Die Safety Engine darf nur Empfehlungen und technische Statuswerte erzeugen. Eine öffentliche Warnung oder Evakuierungsanordnung erfordert die dafür benannte menschliche Stelle und wird nicht durch das System automatisch versendet.

## 4. Nach dem Betrieb

Zu dokumentieren sind mindestens Start-/Landezeiten, UAS-Kennung, Fernpilot, Standort, Geozonenprüfung, Wetter, relevante Systemwarnungen, Abweichungen, Kommunikationsausfälle, Safety-States, Near Misses, Abbrüche, Wartungsbedarf und Meldungen. Rohmedien werden im Phase-4-Modell nicht als Standardbeleg gesammelt; der Datenschutz- und Aufbewahrungszweck muss vorab feststehen.

## 5. Wartung und Änderung

Kein UAS, Sensor, Akku, Firmwarestand, Geofence, Safety-Schwellwert, Modell, Prompt oder Backend darf ohne Änderungsbewertung verwendet werden. Nach sicherheitsrelevanter Änderung sind mindestens Konfigurationsdigest, Regression, Fault Injection, Audit-Replay und unabhängige Vier-Augen-Freigabe erforderlich.

## 6. Stop- und Notfallpflichten

Sofortiger Abbruch bei Verlust der Lageintegrität, unklarer Geozone, C2-Verlust ohne nachgewiesenes Fail-Safe, GNSS-/Positionswiderspruch, Wetterüberschreitung, unzulässiger Annäherung, Personen-/Objektrisiko, unerwartetem UAS-Verhalten oder Cybersecurity-Verdacht. Der Betreiber schützt zuerst Personen am Boden und im Luftraum, stellt eine sichere Rückkehr/Landung her und informiert nach Notfallplan die zuständigen Stellen.

## 7. Rechts- und Quellenbasis

Die Betriebsakte ist insbesondere mit der jeweils geltenden nationalen Umsetzung, der Genehmigung, Regulation (EU) 2019/947, den anwendbaren Produktanforderungen und dem konkreten SORA-/PDRA-Nachweis abzugleichen. Artikel 12 der Verordnung 2019/947 verlangt für die spezifische Kategorie eine Bewertung der Risikobewertung und Mitigations; die Genehmigung legt Umfang, Bedingungen, Kompetenz, Orte, Mitigations und relevante Records fest. [1]

[1]: https://eur-lex.europa.eu/eli/reg_impl/2019/947/oj/eng "Commission Implementing Regulation (EU) 2019/947"
