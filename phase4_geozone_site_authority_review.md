# Phase 4 – Geozonen- und Standortprüfung für Behördenbetrieb

**Status:** Behörden-Checkliste und Nachweisstruktur.
**Wichtig:** Ohne Mitgliedstaat, Koordinaten, UAS-Muster, Betriebsart und konkreten Betreiber ist dies keine Standortfreigabe.

## 1. Entscheidungsreihenfolge

Die Standortprüfung erfolgt in dieser Reihenfolge:

1. Mitgliedstaat, zuständige nationale Luftfahrtbehörde und Staat der Betreiberregistrierung festlegen.
2. Betriebsart beschreiben: VLOS/BVLOS, Tag/Nacht, Höhe, Start/Landung, UAS-Anzahl, Personenansammlung, Fernpilot-/Observerstruktur und C2.
3. UAS-Kategorie und Genehmigungspfad prüfen: open, specific mit STS/PDRA/SORA oder gegebenenfalls LUC.
4. exakte Koordinaten, Höhenreferenz, Betriebsvolumen, Bodenrisikopuffer, Notlandeplätze und Ausweichflächen festlegen.
5. alle statischen, dynamischen und temporären Geozonen abfragen.
6. Luftraum-, Boden-, Datenschutz-, Lärm-, Veranstaltungs- und Rettungsdienstrestriktionen zusammenführen.
7. lokale Behörde, Flugplatz-/Heliportbetreiber, ANSP/U-space-Stellen und Grundstücks-/Veranstaltungsverantwortliche schriftlich abstimmen.
8. Ergebnis in SORA, Operations Manual, Karten, Briefing und Startfreigabe übernehmen.

## 2. Geozonenregister

| Prüffeld | Zu erfassen | Nachweis | Stop-Kriterium |
|---|---|---|---|
| UAS-Geozone nach Art. 15 | Typ, Geometrie, vertikale Grenzen, Bedingungen, Ausnahmen | offizieller nationaler Datensatz, Abrufzeit, Hash | Geometrie oder Gültigkeit unklar |
| Flugplatz/Heliport | CTR/ATZ, Schutzbereich, Betriebszeiten, lokale Verfahren | AIP/NOTAM/Behördenquelle | fehlende Freigabe/Koordination |
| kontrollierter Luftraum | Klassen, Sektoren, Höhen und Aktivierungszeiten | offizielle Luftfahrtkarte/ANSP | unklare Zuständigkeit |
| temporäre Beschränkung | NOTAM, Event- oder Sicherheitszone, kurzfristige Aktivierung | zeitnaher Abruf und Operator-Check | nicht aktuell verifiziert |
| U-space | ausgewiesener U-space-Luftraum, USSP, verpflichtende Dienste | nationale Ausweisung, USSP-Vertrag/Service | Pflichtdienst nicht verfügbar |
| kritische Infrastruktur | Energie, Verkehr, Regierung, Gefahrenbereiche | nationale/lokale Quellen | keine Eigentümerfreigabe |
| Schutzgebiete | Naturschutz, Wildtiere, Lärm-/Umweltauflagen | Umwelt-/Kommunalbehörde | Umweltauflage verletzt |
| Menschenansammlung | Stadion, Familienbereiche, Ein-/Ausgänge, Rettungswege | Veranstalter-/Behördenplan | Bodenrisiko nicht beherrscht |
| Nachbaroperationen | andere UAS, Hubschrauber, Rettungs- oder Medienflüge | lokale Koordination | Konflikt nicht auflösbar |

EASA weist darauf hin, dass Mitgliedstaaten UAS-Geozonen einrichten und Betreiber relevante Zonen prüfen müssen. Verordnung (EU) 2019/947 regelt Geozonen in Art. 15; nationale Formate, Karten und Aktualisierungswege sind deshalb entscheidend. [1] [2]

## 3. Standortdatenblatt

Für jeden Standort wird ein unveränderliches Datenblatt geführt:

| Feld | Inhalt |
|---|---|
| Standort-ID | eindeutige Version und Ansprechpartner |
| Koordinaten | WGS84, Genauigkeit, Höhenreferenz |
| Betriebsvolumen | Polygon/Radius, untere/obere Höhe, Zeitfenster |
| Bodenrisikozone | Bevölkerung, Infrastruktur, Familienbereiche, Zufahrten |
| Start/Landung | Flächen, Absperrung, Notlandeoptionen, Rettungszugang |
| Air Risk | Luftverkehr, Hubschrauber, Rettung, Nachbar-UAS |
| Wetter | Wind, Sicht, Niederschlag, Gewitter, lokale Effekte |
| Kommunikation | C2, Telemetrie, Fallback, Abdeckung, Interferenz |
| Geozonen | Quelle, Version, Abrufzeit, Hash, Freigabestatus |
| Verantwortliche | Betreiber, Fernpilot, Observer, Standort, Behörden |
| Datenschutz | Kamerablickfelder, Maskierung, Rohdatenverbot, Information |
| Notfall | Feuerwehr, Rettungsdienst, Polizei, Krankenhaus, Sammelpunkte |
| Eigentum/Zugang | Grundstück, Startfläche, Absperr- und Publikumsrechte |

## 4. Räumliche Integritätsprüfung

Die technische Prüfung muss nicht nur einen Punkt im Zentrum prüfen. Sie vergleicht das komplette dreidimensionale Betriebsvolumen einschließlich Sicherheitsmargen, Notlandevolumen, UAS-Reichweite bei C2-Verlust, Winddrift, GNSS-/Positionsunsicherheit und maximaler Zeit bis zur sicheren Landung mit allen Geozonen.

Eine Geozone gilt nur als geprüft, wenn ihre Geometrie, Höhenbezug, Zeitgültigkeit und Datenquelle bekannt sind. Bei widersprüchlichen Quellen gilt die restriktivere Annahme und `FAIL_CLOSED` beziehungsweise Behördenklärung.

## 5. U-space-Prüfung

Ist der Standort in U-space ausgewiesen, muss geprüft werden, welche verpflichtenden U-space-Dienste und Informations-/Verkehrsanforderungen gelten. EASA beschreibt U-space als Rahmen für bestimmte UAS-Geozonen unter spezifischen Anforderungen und Diensten; zusätzlich gelten Anforderungen an Informationssicherheitsrisiken mit möglicher Auswirkung auf die Flugsicherheit. [3]

Vor Betrieb sind daher U-space-Luftraum, zuständiger USSP, Netzdienst-/Informationsdienst, Anmeldung/Autorisierung, Traffic Information, Network Identification/Remote Identification soweit anwendbar und Ausfallverfahren mit der zuständigen Stelle zu klären. Das Projekt darf diese Dienste nicht simulieren und anschließend als erfüllt behaupten.

## 6. Behörden- und Stakeholder-Matrix

| Stelle | Prüffrage | Ergebnis |
|---|---|---|
| Nationale Luftfahrtbehörde | Genehmigung, SORA/PDRA, Geozonen, Formulare | schriftliche Auskunft/Akte |
| ANSP/Flugverkehr | Luftraum, temporäre Restriktionen, Koordination | Freigabe/Verfahren |
| Flugplatz/Heliport | lokale Betriebs- und Schutzverfahren | Zustimmung/Koordination |
| U-space/USSP | Pflichtdienste und Ausfallprozesse | Service-/Betriebsnachweis |
| Veranstalter | Crowd, Rettungswege, Kommunikation, Verantwortlichkeit | Betreibervertrag |
| Polizei/Feuerwehr/Rettung | Notfall, Schutzbereich, Einsatzpriorität | Notfallplan |
| Kommune/Grundstück | Zugang, Start-/Landeflächen, Lärm, lokale Regeln | Standortfreigabe |
| Datenschutzbehörde/DPO | DPIA, Kamerabetrieb, Information, Löschung | Datenschutzfreigabe |
| Versicherung | Deckung des konkreten Betriebs | Deckungsbestätigung |

## 7. Go/No-Go-Matrix

**GO** nur bei vollständiger Geozonenquelle, genehmigtem Betriebsvolumen, aktueller NOTAM-/Restriktionsprüfung, SORA-/PDRA-Abdeckung, qualifiziertem Personal, Notfall- und C2-Plan, Datenschutzfreigabe, Versicherungsnachweis und dokumentierter menschlicher Startentscheidung.

**NO-GO** bei ungeklärter temporärer Zone, unvollständiger Höhenreferenz, fehlender Flugplatzkoordination, nicht verfügbarer Pflichtdienstleistung, unbeherrschtem Bodenrisiko, fehlender Rettungs- oder Notlandefläche, unbekannter Kommunikationsabdeckung, unqualifiziertem Personal oder nicht nachvollziehbarer Konfigurations-/Geofence-Integrität.

## 8. Behördenpaket

Einreichbar beziehungsweise abstimmbar werden vorbereitet:

- Anschreiben und Betreiber-/Produktrollen;
- ConOps;
- Standortdatenblatt und Geozonenregister;
- SORA 2.5 oder begründeter PDRA-/STS-Pfad;
- Betriebsvolumen- und Notfallkarten;
- Operations Manual;
- UAS-/Firmware-/Sensor- und Wartungsnachweise;
- Kompetenz- und Schulungsakten;
- Safety Case und unabhängige Review;
- C2-/Kommunikations- und Fail-Safe-Konzept;
- Datenschutz-/DPIA- und Datenflussunterlagen;
- Cybersecurity-, SBOM- und Incident-Prozess;
- Versicherung und Haftungsmatrix;
- Record-/Melde- und Änderungsmanagement.

## Quellen

[1]: https://eur-lex.europa.eu/eli/reg_impl/2019/947/oj/eng "Commission Implementing Regulation (EU) 2019/947, insbesondere Art. 11–15 und Betreiberpflichten"
[2]: https://www.easa.europa.eu/en/light/topics/geo-zones-know-where-fly-your-drone "EASA Geo-Zones"
[3]: https://www.easa.europa.eu/en/document-library/easy-access-rules/easy-access-rules-u-space-regulation-eu-2021664 "EASA Easy Access Rules for U-space, Regulation (EU) 2021/664 und Informationssicherheit"
[4]: https://www.easa.europa.eu/en/domains/drones-air-mobility/operating-drone/specific-category-civil-drones/specific-operations-risk-assessment-sora "EASA SORA 2.5"
