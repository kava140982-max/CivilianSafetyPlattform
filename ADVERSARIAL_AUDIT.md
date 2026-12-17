# Adversarial Mathematical Hardening Audit (v2)

## Integritätsprotokoll

| Prüfung | Befund | Schweregrad |
|---|---|---|
| Matrix | 510 Runs, 3 × 17 Zellen, jede Zelle n=10 | info |
| Seeds | [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0] | warn: feste Seed-Menge, keine Generalisierung über andere Seeds |
| Wertebereiche | Alle normierten Metriken in [0,1], delivered ≤ sent | info |
| Ratio | max. Abweichung communication_reliability vs delivered/sent: 0.0000004987 | info: abgeleitete Größe |
| Success-Tiers | full=389, degraded=115, failed=6 | info: erstmals Trennschärfe vorhanden |

## Statistische Regeln

Die 10 Seeds erlauben deskriptive SDs und deterministische Bootstrap-CIs. Es werden weiterhin keine p-Werte oder Signifikanzbehauptungen ausgegeben, weil der Runner keine gepaarte Wilcoxon-/Interaktionsanalyse mit Holm-Korrektur implementiert. Die CIs sind modell- und Seed-set-abhängig.

## Neue Befunde

- Die Nullwerte der alten Version sind geschlossen: Reaktionszeit und Wiederherstellungszeit werden deterministisch aus Kommunikationszuverlässigkeit und Redundanz abgeleitet; `time_to_safe_state` benötigt zehn sichere Folgeschritte.
- `mission_success` ist nicht mehr konstant: Der Report unterscheidet `full`, `degraded` und `failed`.
- Die Strategieeffekte sind weiterhin kontextabhängig. Distributed kann in einzelnen kombinierten Szenarien beim Risiko besser sein, verursacht aber häufiger Safety-Blocks; daraus folgt keine globale Rangfolge.
- Die sechs Failure-Injection-Szenarien erhöhen die Abdeckung, sind aber bewusst konservative Proxy-Modelle und keine vollständige physikalische oder protokolltechnische Fehlerinjektion.

## Ampel-Fazit

| Strategie | Ampel | Konfidenz |
|---|---|---|
| Average Consensus | Gelb | mittel für diese zehn Seeds, nicht generalisierbar |
| Weighted Consensus | Gelb | mittel für diese zehn Seeds, nicht generalisierbar |
| Distributed Consensus | Gelb/Rot in Kommunikationsstressfällen | mittel für diese zehn Seeds, szenarioabhängig |

## Verbleibende Grenzen

Es fehlen ein formaler Interaktionstest Szenario×Strategie, eine Mehrfachtestkorrektur für Paarvergleiche, externe unabhängige Replikation, echte Coverage-Messung und detailliertere Protokollmodelle für Reordering/Byzantine/Clock-Skew. Diese Lücken werden nicht durch erfundene Werte geschlossen.
