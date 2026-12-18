# Mutation-Triage – Gruppe 1/6

## Kampagnenstand nach GO

Die ursprüngliche Ausgangskampagne auf Commit `e1685d463dbaa1783a506efd76229675aee6cd49` ergab **970 Mutationen: 910 killed, 59 survived, 1 timeout**. Nach Ergänzung der Regressionstests ergab der frische Voll-Lauf **970 total, 950 killed, 19 survived, 1 timeout, 0 suspicious**. Die Gesamtsuite besteht aktuell aus **284 passed, 2 subtests passed**.

Diese erste Zehnergruppe enthielt in der Ausgangstriage zehn Survivors. Die neuen JSON-Schema- und Toleranzdiagnosetests killen fünf Mutationen: die beiden abweichenden JSON-Key-Namen sowie drei nichtnumerische Toleranz-/Diagnosevarianten. Fünf Mutationen überleben: drei reine Einrückungsvarianten von `to_json` und zwei Varianten, die das explizite `dtype=float` bei bereits float-normalisierten Außenquadratwerten entfernen. Sie ändern im geprüften Vertrag keine JSON-Werte beziehungsweise keine numerischen Ergebnisse.

Der vollständige Bericht mit allen sechs ursprünglichen Zehnergruppen, den aktuellen 19 Survivors, dem Timeout, Testnachweisen und offenen Grenzen steht in [Mutation-Triage: 59 Survivors und Timeout](/home/ubuntu/CivilianSafetyPlattform/MUTATION_TRIAGE_59_TIMEOUT.md).
