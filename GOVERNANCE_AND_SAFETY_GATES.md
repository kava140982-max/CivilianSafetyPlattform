# Governance- und Safety-Gates

Dieses Repository ist ein passiver, synthetischer Forschungsbenchmark. Ein grüner Test- oder CI-Lauf ist keine Freigabe für reale autonome Systeme.

## Freigabestufen

| Stufe | Bedeutung | Mindestnachweis |
|---|---|---|
| G0 – Entwicklung | lokale Änderungen | gezielte Tests, `git diff --check` |
| G1 – reproduzierbarer Forschungsstand | veröffentlichbarer Benchmarkstand | vollständige Python-/Julia-Tests, Fuzzing, SBOM, reproduzierbarer Report |
| G2 – unabhängige technische Prüfung | externe technische Bewertung | unabhängige Review von Modellannahmen, Threat Model, Numerik und Performance |
| G3 – praktische Nutzung | reale oder produktionsnahe Verwendung | formale Gefahrenanalyse, Betreiberverantwortung, Datenschutz, Human-in-the-loop, regulatorische Prüfung und validierte Betriebsgrenzen |

Der aktuelle Repository-Stand darf höchstens als G1-Forschungsstand bezeichnet werden, solange kein unabhängiger G2-Review vorliegt.

## Blockierende Zustände

Die folgenden Zustände dürfen niemals als automatische Freigabe interpretiert werden:

- ungültige oder nichtendliche Eingaben,
- fehlende oder widersprüchliche Sensor-/Agentendaten,
- Solver-`UNKNOWN` oder Timeout,
- nicht reproduzierbare Reports,
- unbekannte Szenarien oder Schemaabweichungen,
- überschrittene Ressourcen- oder Performancebudgets,
- ungeklärte Mutation-Survivors mit möglicher Semantikänderung,
- fehlende menschliche Prüfung bei `REVIEW` oder `FAIL_CLOSED`.

## Verantwortlichkeiten

Vor einem G2-/G3-Schritt müssen mindestens eine technische verantwortliche Person, eine Safety-/Risikoverantwortliche Person und eine Datenschutz-/Rechtsverantwortliche Person benannt werden. Die Freigabe muss den geprüften Commit, Konfiguration, Seeds, Hardware-/Runnerprofil, Testdaten und offenen Restrisiken referenzieren.

## Mindestprüfungen vor praktischer Nutzung

1. Gefahrenanalyse mit Worst-Case- und Fehlereinjektionen.
2. Nachweis der Fail-Closed- und Human-in-the-loop-Pfade.
3. Prüfung auf Datenschutz, Kinder-/Personenschutz und Datenminimierung.
4. Bedrohungsmodell für manipulierte, verspätete und widersprüchliche Daten.
5. Unabhängiger Review der Numerik, Geometrie, Ressourcen- und Laufzeitgrenzen.
6. Validierung auf repräsentativen, freigegebenen Testdaten.
7. Definierte Abbruch-, Degradations- und Wiederanlaufverfahren.
8. Dokumentierte regulatorische und vertragliche Verantwortlichkeiten.

Keine dieser Prüfungen wird durch Mutationstests, Coverage oder einen erfolgreichen Benchmark ersetzt.
