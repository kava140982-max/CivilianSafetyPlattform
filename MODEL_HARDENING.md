# Model Hardening

`reaction_time = (0.5 s + 2.0 s × (1 - communication_reliability)) × strategy_factor` ist ein deterministisches, transparentes Simulationsmodell und keine reale Flugzulassungs- oder Human-Factors-Aussage. Der Faktor beträgt 1,0 für Average, 0,95 für Weighted und 1,10 für Distributed. `time_to_safe_state` wird erst nach zehn aufeinanderfolgenden sicheren Schritten gesetzt und zusätzlich um Reaktionszeit und einen Stabilitätsanteil erweitert; ohne solchen Abschnitt gilt die Simulationsdauer plus diese Zuschläge. `recovery_time` ist bei Ausfällen proportional zu fehlender aktiver Redundanz, Safety-Blocks und Reaktionszeit.

Success-Tiers:

- `full`: Risiko ≤ 0,22, höchstens 130 Safety-Blocks und Stabilität ≥ 0,72.
- `degraded`: Risiko ≤ 0,30, höchstens 180 Safety-Blocks und Stabilität ≥ 0,55.
- `failed`: sonst.

`mission_success` wird ausschließlich aus `success_tier != failed` abgeleitet. Die Beobachtungsziele nutzen die jeweilige Konsensschätzung: Average den Schwerpunkt, Weighted Vertrauensgewichte, Distributed die lokale Schätzung. Dadurch werden Unterschiede bei Latenz, Paketverlust und Partitionen messbar.

Die Schwellen sind Sicherheits-/Benchmark-Konventionen für diese Simulation. Sie sind zu kalibrieren und nicht als reale Einsatzgrenzen zu verwenden. Sensitivität kann über `config.json`, Seeds und die Szenariomultiplikatoren reproduzierbar untersucht werden.
