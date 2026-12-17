# Performance Analysis (Hardening v2)

Die aktuelle Auswertung basiert auf 510 echten Läufen: 3 Strategien × 17 Szenarien × 10 Seeds (1–10). Alle Zellaggregate im JSON enthalten n=10, SD, Median, IQR, Min/Max und ein deterministisches 95%-Bootstrap-CI mit 10.000 Resamples.

## Gesamtvergleich

| Strategie | Risiko | Abdeckung | Stabilität | Safety-Blocks |
|---|---:|---:|---:|---:|
| average_consensus | 0.2061 | 0.9391 | 0.7787 | 116.3 |
| weighted_consensus | 0.2062 | 0.9391 | 0.7784 | 116.4 |
| distributed_consensus | 0.2074 | 0.9391 | 0.7622 | 120.6 |

## Gekoppelte Netzwerkausfälle + hohe Latenz

| Strategie | Risiko | Abdeckung | Stabilität | Safety-Blocks | Full/Degraded/Failed |
|---|---:|---:|---:|---:|---|
| average_consensus | 0.2378 | 0.9350 | 0.7735 | 127.2 | 0/10/0 |
| weighted_consensus | 0.2371 | 0.9350 | 0.7700 | 127.9 | 0/10/0 |
| distributed_consensus | 0.2510 | 0.9350 | 0.5845 | 181.5 | 0/4/6 |

## Interpretation

Die ursprüngliche Single-Seed-Lücke ist durch zehn Seeds pro Zelle reduziert, aber nicht vollständig beseitigt: Die Replikation deckt nur diese zehn festen Seeds ab. Weighted und Average liegen im Mittel nahe beieinander; Distributed zeigt im Mittel geringere Stabilität und mehr Safety-Blocks, wobei die Rangfolge je Szenario kippen kann. Aussagen bleiben deskriptiv, solange keine zusätzliche Interaktions- oder gepaarte Signifikanzanalyse mit dokumentierter Mehrfachtestkorrektur durchgeführt wird.

Die sechs Failure-Injection-Szenarien sind im Katalog enthalten. Die aktuelle Standardbibliotheks-Implementierung modelliert sie über die vorhandenen sicheren Abstraktionen (Konfliktbeobachtung, Latenz, Verlust, Partition und Ausfall); sie ist keine reale Sensor- oder Netzwerksicherheitszertifizierung.
