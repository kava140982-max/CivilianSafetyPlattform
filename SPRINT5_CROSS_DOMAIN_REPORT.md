# Sprint 5 – Cross-Domain-Prüfung

## Fragestellung

Kann derselbe Assurance-Core drei fachlich unterschiedliche Systeme prüfen, ohne domänenspezifische Sonderlogik im Core?

## Ergebnis

Ja, auf Vertragsebene und für die deklarative Szenarioprüfung: Energie, Robotik und Distributed IT erzeugen jeweils ein eigenes Szenario, verwenden aber denselben `universal-scenario/1.0`-Vertrag, dieselbe Normalisierung, dieselbe Failure-Injection-Struktur und denselben `assurance_core.evaluate_adapter`-Pfad.

Der Core enthält keine Domain-Strings und keine Domain-Verzweigung. Die fachliche Semantik bleibt in den Adaptern. Der Core prüft nur den gemeinsamen Vertrag und erzeugt eine domänenneutrale `AssuranceRun`-Zusammenfassung.

## Referenzdomänen

| Domäne | Szenario | Repräsentierte Fehler |
|---|---|---|
| Energie | Verteiltes Microgrid | Paketverlust, Partition, Frequenz-/Zustandsgrenzen |
| Robotik | Koordinierte Roboterflotte | Agentenausfall, Timeout, Separation, Safe-Stop |
| Distributed IT | Replizierte Services | Inkonsistenter Replica-State, bounded recovery, Retry-Budget |

## Geprüfte Eigenschaften

- Alle drei Adapter bestehen denselben Contract-Validator.
- Gleiche Seeds erzeugen pro Adapter reproduzierbare Szenario-Hashes.
- Unterschiedliche Seeds verändern die Szenario-Identität.
- Fehlerklassen `network`, `agent`, `time`, `data` und `resource` werden über denselben Failure-Injection-Vertrag verarbeitet.
- Manipulierte Agenten-IDs werden unabhängig von der Domäne abgewiesen.
- Alle drei Module lassen sich über dieselbe Registry- und Capability-Policy registrieren.
- Ein AST-Grenztest prüft, dass der Core keine domänenspezifischen Strings oder `domain`-Verzweigungen enthält.

## Aussagegrenze

Dies weist die technische Universalität der Contract-/Normalisierungsgrenze nach. Es ist kein Nachweis, dass die drei fachlichen Modelle inhaltlich vollständig, realitätsgetreu oder sicherheitszertifiziert sind. Fachliche Invarianten und Metriken bleiben domänenspezifisch und dürfen nicht als globale Rangliste verglichen werden.
