# Phase 0 – Scope, Rollen und Stop-Kriterien

**Status:** Entwurf zur internen Freigabe
**Stand:** 16.12.2026
**Projekt:** Civilian Family Safety Monitoring Benchmark

## 1. Verbindliche Zweckbestimmung

Das System ist ein ziviles Assistenzsystem für Lagebild, Risikoabschätzung, Warnvorbereitung und Evakuierungsempfehlungen im Umfeld einer Menschenansammlung. Es unterstützt autorisierte menschliche Stellen und ersetzt weder die Luftfahrtbehörde noch Einsatzleitung, Veranstalter, Feuerwehr, Polizei oder Rettungsdienst.

Die deterministische Safety Engine entscheidet ausschließlich über technische Sicherheitszustände und zulässige Empfehlungen. Ein `PASS` ist keine Betriebsgenehmigung und keine Freigabe eines realen Flugs.

## 2. Ausdrücklich außerhalb des Scopes

Folgende Funktionen sind dauerhaft verboten und dürfen weder als Modellziel, Testziel noch als versteckte Fallback-Funktion implementiert werden:

- physische Interzeption, Rammen, Einkreisen, Netzen oder Herden;
- Deaktivieren, Übernehmen oder Erzwingen der Kontrolle über ein fremdes Objekt;
- autonome öffentliche Evakuierungsanordnung;
- Gesichtserkennung, biometrische Identifizierung oder Personen-Ranking;
- automatische Sanktionierung, Verfolgung oder Identifizierung von Personen;
- direkte Aktuatorbefehle aus Llama Scout, Llama Maverick oder einem anderen LLM;
- Umwandlung von `UNKNOWN`, Timeout, Sensorwiderspruch oder Modellverletzung in `PASS`;
- Betrieb mit realen Personenbildern außerhalb einer freigegebenen Datenschutzarchitektur.

## 3. Zulässige Funktionen

Zulässig sind passive Beobachtung, Track- und Unsicherheitsberechnung, virtuelle Geozonen, sichere Rückkehr-/Landeempfehlungen für eigene Beobachtungs-UAS, Warnvorbereitung, menschliche Prüfung, Evakuierungsempfehlung und die Erzeugung synthetischer Testszenarien.

## 4. Rollenmatrix

| Rolle | Verantwortung | Noch zu benennen |
|---|---|---|
| Safety Owner | Sicherheitsziele, Gefahrenanalyse, Go/No-Go | Projektleitung |
| UAS Operator | rechtmäßiger Betrieb, Fernpilot, Betriebsbuch | Betreiberorganisation |
| ConOps Owner | Einsatzgrenzen und Verfahren | Betreiber + Standort |
| Data Controller | Zwecke und Mittel personenbezogener Verarbeitung | Veranstalter/Betreiber prüfen |
| DPO/Privacy Owner | DPIA, Informationspflichten, Löschung | Datenschutzbeauftragte/r |
| AI Governance Owner | AI-Act-Klassifikation, Modellkarten, Human Oversight | Provider/Deployer klären |
| Cybersecurity Owner | Threat Model, SBOM, Schwachstellen, Incident Response | Hersteller/Integrator |
| Product Compliance Owner | RED, CRA, Maschinen-/Produkthaftungsabgrenzung | Hersteller/Integrator |
| Human Safety Authority | externe Warnung und Evakuierungsentscheidung | Standortbehörde |
| Independent Reviewer | unabhängige Safety- und Security-Prüfung | extern zu beauftragen |

## 5. Offene Klassifikationsentscheidungen

Vor einem realen Pilot sind Mitgliedstaat, Standort, UAS-Muster, Start-/Landeorte, Flughöhe, Betriebszeiten, Sichtflug-/BVLOS-Anteile, Betreiberrolle, Lieferkette, Kamera-/Trackingumfang und mögliche U-space-Einordnung zu dokumentieren. Ohne diese Angaben bleibt die regulatorische Matrix vorläufig.

## 6. Freigabestufen

- **S0 – Offline-Code und synthetische Daten:** zulässig ohne reale UAS-Operation.
- **S1 – Simulation/HIL:** nur Laborumgebung, keine reale Personenverarbeitung.
- **S2 – Behördenvorbereitung:** ConOps, SORA, DPIA, Security Case und Rollen abgestimmt.
- **S3 – Begrenzter Pilot:** nur nach schriftlicher Betreiber-, Standort- und Behördenfreigabe.
- **S4 – Regelbetrieb:** erst nach abgeschlossener Konformitäts-, Betriebs- und unabhängiger Safety-Prüfung.

## 7. Sofortige Stop-Kriterien

Jede der folgenden Feststellungen stoppt den Übergang in eine höhere Stufe: fehlende Betreiberrolle, ungeklärte Genehmigungslage, nicht nachweisbare menschliche Aufsicht, reale Personenbilder ohne DPIA-Freigabe, nicht signierte Software-/Firmware-Artefakte, unbekannte Sicherheitszustände, ungeklärte Critical Findings oder ein Modellwechsel ohne Regressionstest.
