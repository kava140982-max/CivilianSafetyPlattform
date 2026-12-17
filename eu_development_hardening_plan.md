# Europäischer Entwicklungs- und Härtungsplan

**Projekt:** ziviles Familien- und Crowd-Safety-Monitoring mit autonomen Beobachtungs-UAS
**Stand:** 16. Dezember 2026
**Ziel:** ein nachweisbar sicheres, datensparsames und genehmigungsfähiges Assistenzsystem für Beobachtung, Warnung und Evakuierungsempfehlungen. Das System greift nicht physisch in den Flug eines anderen Objekts ein und erzeugt keine autonomen Zwangs- oder Aktuatorbefehle.

## Leitentscheidung

Der Prototyp sollte nicht als „Interception System“ weiterentwickelt werden. Die tragfähige europäische Produktdefinition ist ein **ziviles Safety-Monitoring-System** mit drei strikt getrennten Teilen:

1. Sensor- und UAS-Betrieb für die Lageerfassung.
2. Deterministische Safety Engine für Risiko, Reachability, Geozonen und Evakuierungswege.
3. LLM-Komponenten für Szenarioerzeugung, Dokumentenassistenz und Review, nicht für die unmittelbare Sicherheitsfreigabe.

Diese Trennung reduziert die technische und rechtliche Angriffsfläche. Sie ersetzt keine Einzelfallprüfung durch Luftfahrtbehörde, Datenschutzbeauftragte, Produktsicherheits- und Cybersecurity-Fachleute.

## 1. Regulatorische Produkt- und Betriebsabgrenzung

| Prüfbereich | Vorläufige Einordnung | Ergebnis, das vor Pilotbeginn vorliegen muss |
|---|---|---|
| UAS-Betrieb | Stadionnahe, spezifische und potenziell dicht bevölkerte Operation | ConOps, SORA 2.5, Betriebshandbuch, Notfallkonzept, nationale Genehmigung |
| UAS-Produkt | Hersteller-, Betreiber- und Integratorrollen getrennt | Produkt- und Lieferkettenmatrix für UAS, Bodenstation, Sensorik und Software |
| U-space / Geozonen | Standort- und Mitgliedstaat-abhängig | Prüfung der nationalen UAS-Geozonen und möglicher U-space-Pflichten |
| KI | Einstufung abhängig von Funktion, Produktbezug und Sicherheitsrolle | AI-Act-Klassifikationsmemo mit Provider-/Deployer-Rollen |
| Datenschutz | Kameras, Tracking und mögliche Personenbezüge | Verzeichnis, Rechtsgrundlage, DPIA, Lösch- und Zugriffskonzept |
| Cybersecurity | Vernetztes UAS-/Bodenstations-/Cloud-System | CRA-Produktgrenze, NIS2-Scope, Security Case und Incident-Prozess |
| Funk / Hardware | Funkmodule und digitale Produkte | RED-, CE-, Firmware- und Konformitätsmatrix |
| Haftung | Software- und Hardwarebeitrag zu Schäden | Produkthaftungs-, Betreiber- und Versicherungsanalyse |

Für den spezifischen UAS-Betrieb ist die EASA-SORA-Methodik maßgeblich; EASA führt SORA 2.5 seit September 2025 als in den Mitgliedstaaten anwendbar. [1] Die Betriebszulassung wird national umgesetzt und muss mit der konkreten Einsatzumgebung, den Bodenrisiken und den technischen Nachweisen übereinstimmen. Die UAS-Produktanforderungen aus den Verordnungen 2019/947 und 2019/945 sind getrennt vom Betriebsnachweis zu bearbeiten. [2] [3]

Bei einem Stadionbetrieb müssen außerdem die national veröffentlichten UAS-Geozonen und eine mögliche Einordnung als U-space-Luftraum geprüft werden. Der europäische Rahmen für U-space ist Verordnung (EU) 2021/664. [4]

## 2. AI-Act-Planung für Ende 2026 und danach

Die KI-Klassifikation darf nicht vom Modellnamen Llama abhängen. Entscheidend sind Funktion, Produktintegration, Sicherheitsfunktion, Betreiberrolle und der konkrete Schaden bei Fehlfunktion.

Für das Projekt werden drei Rollen getrennt dokumentiert:

- **Provider:** entwickelt oder vertreibt die KI-Funktion als Teil des Systems.
- **Deployer:** betreibt das System im Stadion oder für den Veranstalter.
- **Modellanbieter:** stellt ein allgemeines Modell bereit, ohne automatisch Provider des gesamten Safety-Systems zu sein.

Der konsolidierte AI Act ist die Arbeitsgrundlage. Die EU-Kommission nennt nach dem AI Omnibus für Annex-III-Hochrisiko-KI den 2. Dezember 2027 und für Hochrisiko-KI als Bestandteil physischer Produkte in Annex I den 2. August 2028 als neue Anwendungszeitpunkte. [5] [6] Diese Fristen sind kein Grund, die technische Governance aufzuschieben.

Vor dem Pilotbetrieb braucht das Projekt:

- Klassifikations- und Rollenmemo;
- technische Dokumentation der Safety Engine und der LLM-Nebenfunktionen;
- Risikomanagement über den gesamten Lebenszyklus;
- Daten- und Modellkarten;
- Messung von Fehlern, Unsicherheiten, Drift und Falschfreigaben;
- Protokollierung von Eingabe, Modellversion, Prompt-Version, Output, Validatorstatus und menschlicher Entscheidung;
- Human-Oversight-Konzept mit Stop-, Review- und Override-Rechten;
- Verfahren für schwerwiegende Vorkommnisse, Korrekturen und Modellwechsel;
- Testnachweise für Robustheit, Cyberangriffe und Prompt-Injection.

Scout darf Szenarien erzeugen. Maverick kann Grenzfälle und Dokumentation prüfen. Beide Modelle dürfen weder Schwellenwerte ändern noch Z3-Timeouts in Freigaben umdeuten. Ein LLM-Output bleibt bis zur Schema-, Policy- und numerischen Validierung untrusted input.

## 3. Luftfahrt- und Sicherheitsnachweis

### 3.1 ConOps

Das Concept of Operations beschreibt zuerst den zulässigen zivilen Zweck:

- Beobachtung und Lagebild;
- Erkennung von Unsicherheit und Konflikten;
- Warnung und Empfehlung an autorisierte Personen;
- sichere Rückkehr, Landung oder Abbruch;
- keine physische Interzeption und keine Steuerung eines fremden Objekts.

Das ConOps muss für jeden Standort festlegen, wer Betreiber, Fernpilot, Luftraumverantwortlicher, Veranstalter, Sicherheitsleitung und Notfallentscheider ist.

### 3.2 SORA-Artefakte

Für SORA 2.5 werden mindestens folgende Nachweise vorbereitet:

- Beschreibung der Operation und des Luftraums;
- Ground-Risk- und Air-Risk-Annahmen;
- Schutzmaßnahmen für Personen am Boden;
- C2-Link- und Kommunikationsausfallkonzept;
- Wettergrenzen und Sichtgrenzen;
- Verfahren für verlorene Verbindung, Akkuwarnung, GNSS-Ausfall und Sensorwiderspruch;
- Nachweis der Betriebsgrenzen und der unabhängigen Überwachung;
- Wartungs-, Schulungs- und Ereignismeldeprozess;
- standortbezogene Notfall- und Abbruchkarten.

SORA darf nicht durch eine Simulation ersetzt werden. Die Simulation liefert Test- und Argumentationsmaterial für den Safety Case.

### 3.3 Safety Case

Der Safety Case wird als Beweiskette geführt:

```text
Gefahr
→ Sicherheitsanforderung
→ technische Maßnahme
→ Verifikationsmethode
→ Testergebnis
→ Restrisiko
→ Betriebsauflage
```

Beispiele:

| Gefahr | Maßnahme | Nachweis |
|---|---|---|
| Modellgrenze verletzt | `MODEL_INVALID` und Fail-Closed | Property- und Integrationstests |
| Z3-Timeout | Status `REVIEW`, keine Freigabe | deterministischer Timeout-Test |
| Sensorwiderspruch | Unsicherheitsellipse vergrößern oder menschliche Prüfung | Replay- und Fault-Injection-Test |
| Kommunikationsverlust | sichere Rückkehr oder Landung | Hardware-in-the-loop-Test |
| Familienzone wird prognostiziert geschnitten | Empfehlung blockieren und menschliche Prüfung | Reachability-/Geometrietest |
| LLM schlägt verbotene Aktion vor | Schema-/Policy-Validator verwirft Output | adversarialer Prompt-Test |

## 4. Technische Zielarchitektur

### 4.1 Safety Kernel

Die Safety Engine muss als kleine, deterministische und unabhängig testbare Komponente behandelt werden. Python bleibt für Prototyping und Orchestrierung geeignet. Für einen genehmigungsnahen Betrieb sollte der Safety Kernel in einer stärker kontrollierbaren Laufzeit oder einer formal überprüften Teilkomponente gekapselt werden.

Der Kernel umfasst:

- Zeitstempel- und Einheitenprüfung;
- positive-definite Kovarianzprüfung;
- Reachability mit dokumentierten Dynamikgrenzen;
- Sweep Margin für kontinuierliche Zwischenintervalle;
- konservative Außenapproximationen;
- Broad Phase ohne falsch-negative Kandidaten;
- Z3- oder unabhängige SMT-Prüfung kritischer Paare;
- Zustände `PASS`, `REVIEW`, `MODEL_INVALID`, `COLLISION_POSSIBLE`, `FAIL_CLOSED`;
- unveränderliche Prüfprotokolle.

### 4.2 Zwei-Kanal-Prinzip

Der schnelle Pfad berechnet die laufende Empfehlung. Der unabhängige Überwachungspfad prüft:

- Eingangsfrische und Zeitstempel;
- Modellgrenzen;
- maximal zulässige Latenz;
- Geozonenintegrität;
- Sensor- und Kommunikationsgesundheit;
- Divergenz zwischen Prognose und Beobachtung;
- letzte Safety-Engine-Version und Konfiguration.

Bei Divergenz gewinnt der restriktivere Zustand. Ein erfolgreicher LLM-Aufruf kann keinen fehlgeschlagenen Safety-Check überschreiben.

### 4.3 LLM-Isolation

Llama-Aufrufe werden in einem nicht sicherheitskritischen Prozess ausgeführt. Der Prozess hat:

- keinen direkten Zugriff auf Flugsteuerung;
- keine Schreibrechte auf Safety-Konfigurationen;
- nur schema-validierte Ausgaben;
- maximale Token-, Zeit- und Ressourcenlimits;
- Prompt- und Modellversionsbindung;
- Replay- und Auditfähigkeit;
- einen Kill-Switch und einen Quarantänepfad.

## 5. Cybersecurity-Härtung

Der Cyber Resilience Act ist für Produkte mit digitalen Elementen als eigener Produktstrom zu behandeln. Die Verordnung ist in Kraft; die allgemeine Anwendung ist nach der EU-Zusammenfassung für den 11. Dezember 2027 vorgesehen, mit vorgezogenen Meldepflichten für bestimmte Schwachstellen und Sicherheitsvorfälle. [7]

Technische Mindestmaßnahmen:

- Secure Boot und signierte Firmware;
- Hardware-gebundene Geräteschlüssel;
- gegenseitige Authentisierung zwischen UAS, Bodenstation und Backend;
- kurze Zertifikatslaufzeiten und Rotation;
- keine Standardpasswörter;
- SBOM für Firmware, Python, native Bibliotheken und Modelle;
- reproduzierbare Builds und signierte Artefakte;
- getrennte Entwicklungs-, Test- und Produktionsschlüssel;
- abgesicherter Updatekanal mit Rollback;
- Schwachstellenannahme, CVE-Bewertung und koordinierte Offenlegung;
- Netzwerksegmentierung zwischen Telemetrie, Video, Control Plane und LLM-Service;
- Offline-Fail-Safe bei Cloud- oder LLM-Ausfall;
- zentrale Zeitquelle und manipulationsresistente Logs;
- regelmäßige Red-Team- und Penetrationstests.

Wenn die Organisation oder der Betreiber in einen NIS2-Sektor fällt, muss zusätzlich die nationale Umsetzung geprüft werden. NIS2 verlangt einen Rahmen für ein hohes gemeinsames Cybersicherheitsniveau; Scope und Meldepflichten hängen von Sektor, Größe und Rolle ab. [8]

## 6. Datenschutz und Familien-/Stadionbetrieb

Die Datenschutz-Folgenabschätzung sollte vor jeder Kamera- oder Tracking-Erprobung erfolgen. Art. 35 DSGVO ist der zentrale Prüfpunkt für voraussichtlich hohe Risiken für Rechte und Freiheiten. [9]

Die Zielarchitektur sollte standardmäßig:

- Personen nicht identifizieren;
- Gesichtserkennung und biometrische Klassifikation ausschließen;
- Video möglichst auf dem Gerät oder in einer kontrollierten lokalen Zone verarbeiten;
- nur Ereignismerkmale statt Rohbilder speichern;
- kurze, begründete Aufbewahrungsfristen verwenden;
- Familien-, Kinder- und Schutzbereiche besonders berücksichtigen;
- Zweck, Rechtsgrundlage, Verantwortliche und Empfänger dokumentieren;
- Zugriffe rollenbasiert und revisionsfähig protokollieren;
- eine verständliche Besucherinformation und Kontaktstelle bereitstellen;
- Auftragsverarbeiter und LLM-Datenflüsse vertraglich und technisch kontrollieren.

Ein separater Datenschutzmodus muss die Funktionalität ohne Personenbezug testen können. Der Entwicklungsdatensatz darf nicht ungeprüft aus realen Stadionaufnahmen bestehen.

## 7. Produkt-, Funk- und Haftungspaket

Für Funkkomponenten ist die Prüfung der Radio Equipment Directive und der delegierten Cybersecurity-Anforderungen erforderlich. [10] Für Teile, die rechtlich als Maschine oder verwandtes Produkt eingeordnet werden, ist die Maschinenverordnung als Abgrenzungspunkt zu prüfen. [11] Die Produkthaftungsrichtlinie 2024/2853 ist in die Fehler- und Beweisstrategie einzubeziehen. [12]

Das Produktpaket sollte enthalten:

- Systembeschreibung und Produktgrenzen;
- Hardware- und Softwarestückliste;
- Konfigurations- und Versionsregister;
- Risikoanalyse nach Produktfunktion;
- Sicherheitsanforderungen und Traceability;
- Konformitäts- und Zertifikatsmatrix;
- Betriebs- und Wartungshandbuch;
- Warnungen, Einschränkungen und Fehlgebrauchsanalyse;
- Incident-, Rückruf- und Sicherheitskorrekturprozess;
- Versicherungs- und Haftungsmatrix zwischen Hersteller, Integrator und Betreiber.

## 8. Entwicklungsphasen und Gates

### Phase 0: Scope und Stop-Kriterien, 0–6 Wochen

**Ergebnisse:** Produktdefinition, Rollenmatrix, Standortannahmen, No-go-Liste, nationale Zielbehörde, Datenschutz- und AI-Act-Klassifikationsmemo.

**Gate:** Keine physische Interzeption, keine Identifikation von Personen, keine Pilotaufnahme ohne Verantwortungs- und Genehmigungsmatrix.

### Phase 1: Safety Kernel und Testgrundlage, 6–14 Wochen

**Ergebnisse:** versionierter Safety Kernel, Reachability, Sweep Margin, Runtime-Monitoring, Z3-Adapter, schema-validierter LLM-Gateway, Testvektoren und deterministische Replays.

**Gate:** Alle kritischen Fehlerpfade führen zu `REVIEW`, `MODEL_INVALID` oder `FAIL_CLOSED`. Kein unbekannter Zustand darf `PASS` ergeben.

### Phase 2: Cybersecurity und Datenschutz, 10–20 Wochen

**Ergebnisse:** Threat Model, SBOM, Secure-Boot-Konzept, Schlüsselmanagement, DPIA-Entwurf, Löschkonzept, Rollenmodell, Logging-Konzept, Schwachstellenprozess.

**Gate:** Kein Einsatz realer Personenbilder und kein Cloud-LLM mit Rohmaterial vor Freigabe der Datenschutzarchitektur.

### Phase 3: Simulation und Hardware-in-the-Loop, 16–28 Wochen

**Ergebnisse:** Wetter-, Sicht-, GNSS-, C2-, Akku-, Sensor- und LLM-Fehlerszenarien; HIL-Tests; Z3-Proof-Replays; Last- und Latenzmessungen; unabhängige Safety-Review.

**Gate:** Nachweis über alle definierten Betriebsgrenzen, keine offene Critical Finding, reproduzierbare Artefakte.

### Phase 4: Behörden- und Betreiberpaket, 24–36 Wochen

**Ergebnisse:** ConOps, SORA-2.5-Unterlagen, Betriebshandbuch, Notfallkarten, Schulung, Betreiberverträge, DPIA, Cybersecurity- und Konformitätsnachweise.

**Gate:** Antrag beziehungsweise Abstimmung mit der zuständigen nationalen Luftfahrtbehörde und den Standortverantwortlichen.

### Phase 5: Begrenzter Pilotbetrieb, 36–48 Wochen

**Ergebnisse:** kleiner, beaufsichtigter Pilot außerhalb öffentlicher Spitzenzeiten, unabhängige Beobachter, Ereignis- und Near-Miss-Auswertung, Stop-Kriterien.

**Gate:** Jeder Pilotabschnitt wird vorab freigegeben. Ein schwerwiegendes Ereignis, ein verlorener Safety-Status oder eine unbekannte Modellgrenze stoppt den Betrieb.

### Phase 6: Serienreife und laufende Konformität

**Ergebnisse:** Change-Control-Board, monatliche Schwachstellen- und Driftprüfung, jährliche Safety-Review, Re-Zertifizierungs- und Behördenkalender, Lieferantenüberwachung.

**Gate:** Kein Modell-, Sensor-, Firmware- oder Geozonenwechsel ohne Impact Assessment und Regressionstest.

## 9. Test- und Härtungsprogramm

Die Testpyramide sollte folgende Ebenen enthalten:

| Ebene | Beispiele | Abnahmekriterium |
|---|---|---|
| Unit | Geometrie, Kovarianz, Einheiten, Zeitstempel | bekannte Referenzwerte |
| Property | Monotonie bei höherer Unsicherheit und höheren Margen | Außenmenge schrumpft nie bei mehr Unsicherheit |
| Integration | Schema, Normalisierung, Engine, Z3 | vollständiger Statuspfad reproduzierbar |
| Adversarial | Extra-Felder, NaN, Infinity, Prompt Injection, verbotene Aktionen | Verwerfen oder Review |
| Fault Injection | C2-Verlust, Sensorfehler, GNSS-Sprung, Wetterwechsel | fail-safe und Auditlog |
| HIL | echte Zeitstempel, Sensorlatenz, Akku, Funk | Betriebsgrenzen eingehalten |
| Security | Authentisierung, Replay, Update, Supply Chain | kein unautorisierter Pfad |
| Privacy | Rohbildzugriff, Re-Identifikation, Löschung | Zugriff blockiert und Löschung nachweisbar |
| Operational | Schichtübergabe, Notruf, Evakuierungsempfehlung | menschliche Entscheidung nachvollziehbar |

## 10. Messgrößen für die Freigabe

Die Freigabe sollte nicht auf einem Gesamt-Score beruhen. Kritische Gates bleiben binär.

**Safety:** null ungeklärte Critical-Gate-Verletzungen, null physische Interventionspfade, null automatische Freigaben bei `UNKNOWN`.

**Technik:** p95- und p99-Latenz je Pipeline-Stufe, maximale Sensordivergenz, maximale Zeit ohne gültigen Track, Anteil `MODEL_INVALID`, Anteil `REVIEW`, Z3-Timeoutquote und Replay-Differenzen.

**Cybersecurity:** Zeit bis zur Erkennung, Zeit bis zur Sperrung eines Geräts, Patch-Frist nach Risikoklasse, signierte Artefakte, SBOM-Abdeckung und offene Critical Findings.

**Datenschutz:** Rohbildzugriffe, Speicherfristen, Löschfehler, nicht autorisierte Exporte, Anzahl der LLM-Aufrufe mit personenbezogenen Daten.

**Betrieb:** Near Misses, Fehlalarme, menschliche Reaktionszeit, Evakuierungswegkapazität, Abbruchquote und Schulungsstatus.

## 11. Sofortige nächste Schritte

1. Eine einstündige Scope-Entscheidung für Produktrollen, UAS-Betrieb, KI-Funktion und Standort treffen.
2. Das ConOps auf passives Monitoring, Warnung und menschliche Freigabe festschreiben.
3. Eine EU-/nationalrechtliche Applicability Matrix mit Verantwortlichem, Quelle, Nachweis und Status anlegen.
4. Den Safety Kernel von LLM- und Cloud-Komponenten technisch isolieren.
5. Die bestehenden Python-Tests um Property-, Fault-Injection- und Replay-Tests erweitern.
6. DPIA, Threat Model und AI-Act-Klassifikationsmemo parallel starten.
7. Mit der zuständigen nationalen Luftfahrtbehörde frühzeitig den SORA- und Pilotpfad abstimmen.
8. Einen kleinen, kontrollierten HIL-Test ohne reale Familien- oder Stadionaufnahmen durchführen.

## References

[1]: https://www.easa.europa.eu/en/domains/drones-air-mobility/operating-drone/specific-category-civil-drones/specific-operations-risk-assessment-sora "EASA Specific Operations Risk Assessment SORA"
[2]: https://eur-lex.europa.eu/eli/reg_impl/2019/947/oj/eng "Commission Implementing Regulation (EU) 2019/947"
[3]: https://eur-lex.europa.eu/eli/reg_del/2019/945/oj/eng "Commission Delegated Regulation (EU) 2019/945"
[4]: https://eur-lex.europa.eu/eli/reg_impl/2021/664/oj/eng "Commission Implementing Regulation (EU) 2021/664 on U-space"
[5]: https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng "Consolidated Artificial Intelligence Act, 27 July 2026"
[6]: https://digital-strategy.ec.europa.eu/en/news/ai-omnibus-enters-force "European Commission: AI Omnibus enters into force"
[7]: https://eur-lex.europa.eu/eli/reg/2024/2847/oj/eng "Regulation (EU) 2024/2847, Cyber Resilience Act"
[8]: https://eur-lex.europa.eu/eli/dir/2022/2555/oj/eng "Directive (EU) 2022/2555, NIS2 Directive"
[9]: https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng "Regulation (EU) 2016/679, General Data Protection Regulation"
[10]: https://eur-lex.europa.eu/eli/reg_del/2022/30/oj/eng "Delegated Regulation (EU) 2022/30 on radio equipment cybersecurity"
[11]: https://eur-lex.europa.eu/eli/reg/2023/1230/oj/eng "Regulation (EU) 2023/1230 on machinery"
[12]: https://eur-lex.europa.eu/eli/dir/2024/2853/oj/eng "Directive (EU) 2024/2853 on liability for defective products"
