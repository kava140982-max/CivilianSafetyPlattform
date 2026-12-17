# Semantik und Grenzen der Benchmark-Szenarien

Die Szenarionamen bezeichnen synthetische Belastungs-Proxys in der aktuellen Julia-Simulation. Sie sind keine validierten Modelle realer Sensoren, Fluggeräte, Lufträume oder Menschenmengen. Die Tabelle beschreibt die tatsächlich gesetzten Parameter in `platform.jl`, nicht die Aussagekraft der Namen.

| Szenario | Implementierter Proxy | Nicht modelliert / Grenze |
|---|---|---|
| `normal` | Baseline mit Konfigurationswerten | Keine reale Einsatzumgebung oder Ground-/Air-Risk-Validierung |
| `single_agent_failure` | Ausfall von Agent 5 zum konfigurierten Fehlerzeitpunkt | Kein Hardware- oder Prozessorfehler; bei weniger als fünf Agenten wird die Rolle auf den höchsten vorhandenen Agenten abgebildet |
| `multiple_agent_failure` | Ausfall der Agenten 4 und 5 | Kein gemeinsamer Ursachen- oder Kaskadenfehlermodus; Rollen werden bei kleiner Agentenzahl zusammengeführt |
| `high_packet_loss` | Paketverlustrate mit Faktor 4, begrenzt auf 0,99 | Kein Funkkanal- oder Interferenzmodell |
| `high_latency` | Maximale Latenz mit Faktor 8 | Keine reale Ende-zu-Ende-Latenzmessung |
| `network_partition` | Kommunikationspartition im Kommunikationsmodell | Kein Netzwerk-Topologiemodell |
| `conflicting_observations` | Vergrößerte synthetische Beobachtungsabweichung | Keine sensorphysikalische Fehlerverteilung |
| `dynamic_crowd` | Synthetische periodische Verschiebung der Crowd-Zone | Keine Personenagenten, Dichte- oder Evakuierungsdynamik |
| `multiple_objects` | Derzeit keine zusätzliche Objektinstanz oder zusätzliche Dynamik | Das Szenario ist aktuell semantisch nicht umgesetzt und liefert keinen Nachweis für Mehr-Objekt-Verarbeitung |
| `combined_stress` | Kombinierte Ausfälle, Paketverlust, Latenz, Partition, Beobachtungskonflikt und dynamische Zone | Keine Abdeckung aller Wechselwirkungen realer Fehlermodi |
| `coupled_network_failure_high_latency` | Kombinierte Latenz, Verlust, Partition und Konflikt | Kein Ende-zu-Ende-Netzwerk- oder Sensor-Verbundmodell |
| `byzantine_agent` | Agent-5-Ausfall plus Konfliktflag | Kein böswilliger Agent, keine falschen signierten Nachrichten, keine Byzantine-Agreement-Prüfung |
| `clock_skew` | Latenz-Multiplikator plus Beobachtungskonflikt | Keine verschobenen Uhren, Zeitstempel oder monotone-clock Verletzungen |
| `message_reordering` | Erhöhter Paketverlust und Latenz | Nachrichtenreihenfolge wird nicht explizit vertauscht oder als Sequenz geprüft |
| `partial_observation` | Erhöhter Paketverlust plus Beobachtungskonflikt | Keine geometrisch maskierte oder fehlende Teilbeobachtung |
| `sensor_dropout` | Ausfall von Agent 5 | Kein unabhängiges Sensor- oder Messwert-Dropout-Modell |
| `stale_state` | Erhöhte Latenz | Kein dedizierter Freshness-/Alterungszustand für einzelne Track-Daten |

## Konsequenz für Benchmarkaussagen

Ergebnisse für `multiple_objects`, `byzantine_agent`, `clock_skew`, `message_reordering`, `partial_observation`, `sensor_dropout` und `stale_state` dürfen nur als Ergebnisse der oben beschriebenen Proxys bezeichnet werden. Für `multiple_objects` ist selbst diese Proxy-Aussage nicht gerechtfertigt, weil aktuell keine zusätzliche Objektlogik ausgeführt wird.

Eine statistische Differenz zwischen Strategie-Ausgaben belegt weder eine allgemeine Überlegenheit noch eine Sicherheitswirkung. Ergebnisse sind deskriptiv und gelten nur für Code, Konfiguration, Seeds und die tatsächlich aktivierten Simulationseffekte.
