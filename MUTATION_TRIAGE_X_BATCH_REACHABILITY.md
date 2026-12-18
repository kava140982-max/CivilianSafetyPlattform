# Mutations-Triage: `x_batch_reachability`

**Stand: 17.12.2026.** Aus den 79 `x_batch_reachability`-Survivors der vorigen 969-Mutanten-Kampagne wurden nach Ergänzung direkter Grenz- und Ergebnistests 9 Mutanten im fokussierten Lauf getötet; 70 überlebten den gezielten Nachlauf.

Die neuen Tests prüfen Positions-, Geschwindigkeits-, Kovarianz- und Beschleunigungsformen, leere Eingaben, nicht-endliche Zahlen, Zeitvektoren, Parametergrenzen sowie die numerische Radiusberechnung. Sie erzwingen unter anderem, dass negative Beschleunigung abgewiesen wird, positive Quantile kleiner als 1 zulässig sind, und die Windunsicherheit quadriert in den Unsicherheitsradius eingeht.

**Getötet:** `mutmut_28`, `40`, `41`, `48`, `56`, `154`, `165`, `169`, `237`.

**Weiter offen:** 70 der 79 gezielt wiederholten Survivors. Darunter sind Eingabe-Normalisierung, Grenzvalidierung, Diagnose-Textvarianten und mathematische Mutationen. Sie werden nicht als äquivalent klassifiziert. Ein neuer vollständiger Mutmut-Lauf wurde in diesem Schritt nicht ausgeführt; die Gesamtzahl 969/833/135/1 bleibt daher die Messung der vorigen Kampagne.

Die Regressionstests in `test_python_core_adversarial.py` liefen gezielt mit **32 passed, 20 deselected**. Die Einzelstatus und Diffs der neun getöteten Mutanten liegen in `mutation_evidence/step6_x_batch_mutants.txt`; das fokussierte Laufprotokoll und die Survivorliste befinden sich daneben.

## Schritt 7: Rechen- und Grenzfälle

Ein zusätzlicher Test mit `t=3 s`, positiver Beschleunigung, `visibility_m=100` und `interference=1` verifiziert unabhängig die Beschleunigungs-Ausdehnung (quadratisch in der Zeit), den gedeckelten Sichtweiten-Faktor und den zulässigen Interferenz-Randwert. Der fokussierte 4-Mutanten-Lauf tötete `mutmut_176`, `mutmut_192` und `mutmut_242`; `mutmut_200` überlebte und bleibt offen (nicht äquivalent erklärt). Damit sind von den ursprünglich 79 gezielt wiederholten Survivors inzwischen 12 getötet und **67 weiterhin offen**. Kein vollständiger Mutmut-Lauf wurde ausgeführt.

## Schritt 8: Nicht-Endlichkeitsprüfungen

Die zehn gezielt erneut ausgeführten Varianten `mutmut_108`, `109`, `110`, `111`, `112`, `113`, `116`, `119`, `122` und `125` überlebten. Der Lauf bestätigte keinen zusätzlichen Kill. Weil einige Eingabeprüfungen und die abschließende Prüfung der berechneten Ausgabe überlappende Fail-Closed-Wirkung haben können, sind diese Mutanten nicht automatisch Sicherheitslücken und ebenso wenig als äquivalent bewiesen. Sie bleiben offen; die Zahl für `x_batch_reachability` bleibt 67 offene Mutanten aus den zuvor 79 geprüften.

## Schritt 9: Zehn weitere Survivors – numerische Typnormalisierung

Ein parametrischer Regressionstest speist jeweils eine Eingabe (`positions`, `velocities`, `covariances`, `times`, `max_acceleration`, `wind_xy`) als `longdouble` ein und fordert `float64` für beide Ausgaben. Im fokussierten Lauf wurden alle zehn ausgewählten Konvertierungsvarianten `mutmut_9`, `11`, `14`, `16`, `19`, `21`, `30`, `32`, `37` und `39` getötet. Damit wurden seit der ursprünglichen 79er-Runde **22 Mutanten getötet und 57 bleiben offen**. Der Lauf testete genau zehn Mutanten; er war keine vollständige Mutation-Kampagne.

## Schritt 10: Zehn Shape- und Diagnose-Mutanten

Die nächste ausgewählte Gruppe umfasste `mutmut_42`, `52`, `53`, `54`, `55`, `63`, `64`, `65`, `66` und `76`. Die Tests decken ungültige Zustands-/Kovarianzformen sowie exakt verankerte `ValueError`-Diagnosen für Positionen, Kovarianzen und Zeitvektoren ab. **Alle zehn Mutanten wurden im fokussierten Lauf getötet.** Die vorherige Schwäche der Diagnosetests (Regex-Teiltreffer hätten Änderungen mit Prefix/Suffix übersehen) wurde durch vollständig verankerte Muster behoben.

`mutmut_34` (`reshape(-1)` → `reshape(-2)`) wurde in einem separaten Versuch mit einem gültigen Zwei-Agenten-Fall geprüft und überlebte. Er bleibt offen; es wird keine Äquivalenz behauptet. Die Zahl 47 bezieht sich auf die 79er-Fokusgruppe nach insgesamt 32 bestätigten Kills; im historischen 90er-Datensatz bleiben 58 Einträge UNRESOLVED, weil 11 davon in diesen fokussierten Gruppen nicht erfasst waren. Ein vollständiger neuer Mutmut-Lauf wurde nicht ausgeführt.

## Schritt 11: Zehn Nicht-Endlichkeits-Mutanten

Die Eingabevalidierung für `positions`, `velocities`, `covariances`, `max_acceleration` und `wind_xy` wurde mit exakt erwarteter Meldung `state contains non-finite values` geprüft. Das schließt aus, dass ein späterer Rechenfehler den Test fälschlich bestehen lässt. Die zehn offenen Mutanten `mutmut_108`, `109`, `110`, `111`, `112`, `113`, `116`, `119`, `122` und `125` wurden im gezielten Nachlauf **alle getötet**.

Aktueller Stand des historischen `x_batch_reachability`-Datensatzes: **42 von 90 KILLED, 48 UNRESOLVED**. Die fokussiert betrachtete Gruppe von 79 Kandidaten hat nach 42 bestätigten Kills noch 37 offene Fälle; zusätzlich bleiben 11 historische Survivors außerhalb dieser Fokusgruppe ungeprüft. Kein vollständiger Mutmut-Lauf wurde ausgeführt.

## Schritt 12: Zehn Diagnose-Mutanten

Die nächste Gruppe umfasste `mutmut_87`, `88`, `89`, `92`, `93`, `94`, `151`, `152`, `153` und `182`. Neue Tests verankern die Diagnosen für nicht streng steigende Zeiten, falsche Windform, nicht positiv definite Kovarianz sowie ungültige Zeit-/Beschleunigungs-/Quantilparameter. **Alle zehn wurden im fokussierten Mutmut-Lauf getötet.** Diese Tests prüfen Diagnoseverträge und decken keine zusätzliche Vollkampagne ab.

Im historischen Datensatz sind nun **52 von 90 KILLED und 38 UNRESOLVED**. Ein vollständiger Mutmut-Lauf steht weiterhin aus.

## Schritt 13: Zehn weitere Fehlerpfad-Mutanten

Die Gruppe `mutmut_77`, `78`, `79`, `132`, `133`, `134`, `135`, `183`, `184` und `258` wurde mit exakten Fehlermeldungen zu ungültigen Zeiten, nicht-endlichen Zuständen, Parametern und überlaufenden Ausgaben erneut geprüft. Alle zehn wurden getötet. Insbesondere prüft ein neuer Überlauftest, dass auch bei endlichen Eingaben ein nicht-endliches Rechenergebnis fail-closed mit der definierten Ausgabediagnose abgewiesen wird.

Historischer Stand für `x_batch_reachability`: **62/90 KILLED, 28/90 UNRESOLVED**. Die fokussierten Kampagnen ersetzen keinen vollständigen Mutmut-Lauf.

## Schritt 14: Vierzehn Kandidaten und Semantikanalyse

Im gezielten Lauf wurden 14 offene Kandidaten untersucht: **10 getötet** (`mutmut_149`, `161`, `162`, `205`, `222`, `236`, `24`, `26`, `82`, `85`) und vier überlebt (`34`, `81`, `200`, `221`). Drei Survivors werden mit eng abgegrenzter Begründung als `EQUIVALENT` klassifiziert: `81` (leeres `diff` bei genau einem Zeitpunkt), `200` (der Nenner-Floor ändert den auf 4 gekappten Sichtfaktor in seinem einzigen betroffenen Bereich nicht) und `221` (bei genau zwei Eigenwerten sind die Indizes `-1` und `+1` identisch). `mutmut_34` (`reshape(-1)` → `reshape(-2)`) bleibt UNRESOLVED: die beobachteten Probegrößen reichen nicht als Beweis über den gesamten Vertrag.

Damit weist der historische Datensatz **72 KILLED, 3 EQUIVALENT und 15 UNRESOLVED von 90** auf. Das ist eine manuelle Triage plus fokussierter Nachlauf, keine neue Gesamtmutation-Kampagne.

## Schritt 15: Angriff auf die letzten 15 historischen UNRESOLVED-Einträge

Zwölf Mutanten (`mutmut_96`–`107`) änderten die Feldnamen im Scalar-Validierungs-Dictionary. Die Validierung verwendet diese Einträge nun für präzise Fehlermeldungen (`<parameter> must be finite`); sechs parametrische Tests sichern alle sechs Felder ab. Der fokussierte Lauf tötete alle zwölf.

Die zwei historischen Kovarianz-Mutationen (ursprünglich IDs 137 und 148) wurden nach dem Quellcode-Update als aktuelle Mutmut-IDs 141 und 152 erneut erzeugt. Eine große endliche Kovarianz und speziell konstruierte nahezu singuläre Matrizen töteten beide: Die zweite Konstruktion zeigt, dass `/3` im Float64-Eigenwertpfad den positiven kleinsten Eigenwert auf null rundet, während `/2` ihn positiv erhält. Die große Matrix deckt außerdem Überlauf am geänderten Skalierungspfad ab.

Der letzte historische Mutant `mutmut_34` änderte `.reshape(-1)` zu `.reshape(-2)`. Statt eine nicht dokumentierte NumPy-Negativdimension als Kill auszugeben, wurde die Beschleunigungsnormalisierung auf explizites `.ravel()` refaktoriert. Das ist **RESOLVED_BY_REFACTOR**, kein Mutmut-Kill.

Die 15 vorher UNRESOLVED-Einträge sind damit **14 KILLED, einer durch Refaktorierung geschlossen, null UNRESOLVED**. Über den gesamten historischen 90er-Satz stehen jetzt 86 KILLED, 3 EQUIVALENT (mit separater Begründung) und 1 RESOLVED_BY_REFACTOR. Ein vollständiger Neu-Lauf aller Mutationen bleibt aus; neue Mutanten des aktualisierten Quellstands sind damit nicht bilanziert.

## Aktueller vollständiger Neulauf – 18.12.2026

Der anschließend ausgeführte vollständige Lauf über den aktuellen lokalen Quellstand erzeugte **970 Mutationen: 910 killed, 59 survived und 1 timeout**. Mutmut meldete erfolgreiche Clean-/Forced-Fail-Testläufe und beendete den Lauf mit Exitcode 0. Die aktuelle Survivorliste enthält in `x_batch_reachability` drei Survivors (`mutmut_78`, `mutmut_201`, `mutmut_222`); ihre Diffs und Status sind in `mutation_evidence/full_mutmut_current_2026-12-18.md` sowie der beigelegten Resultatliste dokumentiert.

Diese drei aktuellen IDs sind nicht die alten IDs der 90er-Historienkohorte und ändern deren Bilanz von 86/3/1 nicht. Die vollständige Gesamtverteilung nach Funktion und die unveränderten Rohbelege liegen in `mutation_evidence/full_mutmut_current_2026-12-18.md`, `mutation_evidence/full_mutmut_current_2026-12-18_results.txt` und `mutation_evidence/full_mutmut_current_2026-12-18.log`. Alle 59 Survivors und der Timeout bleiben offene Fälle; es wird keine neue Äquivalenz behauptet.
