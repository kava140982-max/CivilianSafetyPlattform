# Analyseplan für Sensitivität und Inferenzstatistik

**Status:** geplant, nicht als Ergebnis ausgegeben
**Scope:** synthetischer Offline-Forschungsbenchmark; keine reale Sicherheits-, Flug- oder Evakuierungsaussage

## Vorab festgelegtes Design

- **Seeds:** Primärsatz 1–10; Erweiterungssätze 11–110 und 1001–1100. Die Seed-Sätze werden vor jeder Auswertung unverändert gespeichert.
- **Parameterbereiche:** `agents ∈ {1,2,3,4,5,8,9}`, `packet_loss ∈ {0, .01, .05, .10, .25, .50}`, `latency_factor ∈ {1,2,4,8}`, `duration ∈ {0.5, 1.0, 2.0}`, `dt ∈ {0.05,0.1,0.2}`; nur zulässige Konfigurationskombinationen.
- **Endpunkte:** `civilian_residual_risk`, `mission_success`, `observation_coverage`, `coordination_stability`, `safety_blocks`, jeweils mit Zellgröße `n`, Mittelwert, Standardabweichung, Median und IQR.
- **Einheit der Paarung:** gleicher Seed und gleiche Szenario-/Parameterzelle werden zwischen Strategien gepaart. Nicht implementierte Proxy-Szenarien werden nicht als reale Bedeutungen interpretiert.
- **Primärvergleich:** gepaarte Differenz pro Endpunkt und Zelle; zusätzlich robuste Effektgröße (Hodges–Lehmann bzw. gepaarter Rang-Effekt) und 95-%-Konfidenzintervall.
- **Mehrfachtests:** Benjamini–Hochberg-FDR getrennt je Endpunktfamilie; explorative Interaktionstests werden als solche markiert.
- **Interaktionen:** vorab definiertes Modell mit Strategie, Szenario und den numerischen Parametern; Ergebnisse nur bei ausreichender Zellabdeckung berichten.
- **Sensitivität:** Leave-one-seed-set-out, alternative Parameterbereiche und Prüfung der Richtungsstabilität. Kleine Zellen oder numerisch instabile Läufe werden nicht stillschweigend zusammengeführt.

## Auswertungsregeln

1. Vor der Auswertung werden Seeds, Konfiguration, Code-/Tree-ID, Julia-/Paketversionen und Reportgenerator-Hash eingefroren.
2. Deskriptive Ergebnisse werden von inferenziellen Ergebnissen getrennt.
3. Ein signifikanter Unterschied wird nie als Sicherheitswirkung oder allgemeine Überlegenheit bezeichnet.
4. `multiple_objects`, `byzantine_agent`, `clock_skew`, `message_reordering`, `partial_observation`, `sensor_dropout` und `stale_state` werden nur mit dem dokumentierten Proxystatus ausgewertet; `multiple_objects` bleibt bis zu einer echten Objektinstanz aus vergleichenden Claims ausgeschlossen.
5. Fehlende, ungültige oder nicht reproduzierbare Läufe blockieren die Auswertung anstatt durch Imputation oder stilles Überspringen ersetzt zu werden.

## Abnahmekriterien

Der Plan gilt erst als ausgeführt, wenn die Seed-/Parameter-Matrix, Rohreports, Auswertungsskripte, Mehrfachtestkorrektur, Sensitivitätsresultate und unabhängige Reviewentscheidung gemeinsam archiviert sind. Bis dahin bleiben vergleichende Aussagen deskriptiv.
