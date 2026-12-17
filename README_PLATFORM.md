# Civilian Family Safety Monitoring Platform

Die Plattform ist eine zivile, passive Beobachtungssimulation. Das beobachtete Objekt bleibt vollständig passiv: Es gibt keine Interzeption, Waffen-, Kollisions-, Zwangslenkungs- oder Steuerungslogik.

## Ausführung

Voraussetzung ist Julia 1.9 oder neuer. Die Plattform verwendet ausschließlich Julia-Standardbibliotheken:

```bash
julia benchmark_runner.jl config.json report.json
julia --project=. test/runtests.jl
```

`config.json` wird tatsächlich eingelesen. Der Runner führt standardmäßig alle zehn Szenarien mit Average-, Weighted- und Distributed-Consensus aus. Für reproduzierbare Wiederholungen werden `seed` und `runs` verwendet.

## Architektur

`platform.jl` bündelt die fachlichen Schichten: Konfigurations- und Szenariomanagement, begrenzte Agentensicht, Kommunikationssimulation, austauschbare Strategien, Safety-Gates, Ereignisprotokoll und Ergebnisexport. Die vorhandenen Module `types.jl`, `physics.jl`, `comms.jl`, `algorithms.jl` und `safety.jl` bleiben als wiederverwendbare Kernmodule erhalten.

Agenten erhalten nur lokale Zustellungen aus der Kommunikationswarteschlange. Paketverlust, variable Latenz, Partitionen, widersprüchliche Meldungen, Agentenausfälle und dynamische Menschenzonen werden szenariobasiert erzeugt. Sicherheitsentscheidungen fail-closed: Bei einer blockierten Zielposition bleibt der Agent stehen; Emergency-Brake-Zustände werden protokolliert.

## Szenarien

`normal`, `single_agent_failure`, `multiple_agent_failure`, `high_packet_loss`, `high_latency`, `network_partition`, `conflicting_observations`, `dynamic_crowd`, `multiple_objects`, `combined_stress` und `coupled_network_failure_high_latency` sind im Katalog definiert und können in Benchmark-Aufrufen verglichen werden. Das neue gekoppelte Szenario kombiniert eine persistente Netzwerkpartition, erhöhten Paketverlust, zwölffache maximale Latenz und widersprüchliche Beobachtungsdaten.

## Metriken

- **civilian_residual_risk:** Mittelwert des aus Objekttrajektorie und Menschenzone berechneten vorhergesagten Risikos.
- **observation_coverage:** Anteil der Simulationsschritte, in denen das Objekt innerhalb der sicheren Beobachtungsrisikoschwelle liegt.
- **coordination_stability:** Aus Formation- und Zielabweichungen abgeleitete Stabilität.
- **reaction_time / time_to_safe_state:** Erster Simulationszeitpunkt mit Risiko höchstens 0,25; falls nicht erreicht, Simulationsdauer.
- **communication_reliability:** Zugestellte Nachrichten geteilt durch versuchte Nachrichten.
- **fault_tolerance:** Anteil aktiver Agenten nach Ausfällen.
- **recovery_time:** Zeit bis zum nächsten sicheren Zustand.
- **safety_blocks / emergency_brakes:** Tatsächlich protokollierte blockierte Zielentscheidungen bzw. Notbremsen.

Jeder Lauf wird als JSON gespeichert; es werden keine Platzhalterwerte verwendet. Für wissenschaftliche Auswertung können die Laufwerte anschließend mit Mittelwert, Standardabweichung, Minimum und Maximum aggregiert werden (`mean_stats`).
