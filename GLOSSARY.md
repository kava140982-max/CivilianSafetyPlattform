# Metrics Glossary

- `civilian_residual_risk` (0–1): Mittel des prädizierten Risikos aus Objekttrajektorie und Menschenzone.
- `observation_coverage` (0–1): Anteil sicher beobachtbarer Simulationsschritte.
- `coordination_stability` (0–1): normierte Formation-/Zielstabilität.
- `reaction_time` (s): deterministische Kommunikationsreaktionsschätzung.
- `time_to_safe_state` (s): Zeitpunkt nach zehn sicheren Folgeschritten oder Simulationsende.
- `communication_reliability` (0–1): delivered/sent.
- `fault_tolerance` (0–1): aktiver Agentenanteil nach Ausfällen.
- `recovery_time` (s): Redundanzverlust plus Reaktionszeit.
- `safety_blocks`, `emergency_brakes`: Ereigniszähler.
- `success_tier`: `full`, `degraded` oder `failed`; `mission_success` wird daraus abgeleitet.
