# Robustness and Failure Injection

Zusätzlich zu den Grundszenarien enthält der Katalog `byzantine_agent`, `clock_skew`, `message_reordering`, `partial_observation`, `sensor_dropout` und `stale_state`. Die vorhandene Kommunikationsabstraktion modelliert diese konservativ über Konfliktbeobachtungen, Latenz, Paketverlust und lokale Ausfälle; es gibt keine physische Interzeption oder Objektsteuerung.

Bei geringer Kommunikationszuverlässigkeit, Agentenausfällen oder Partitionen greifen Safety-Blocks und lokale Notbremsen. Die Simulation beendet sich nach einer konfigurierten Dauer; ein hängender residenter Prozess ist nicht vorgesehen. Die 10 Seeds pro Szenario werden im Report ausgewiesen.
