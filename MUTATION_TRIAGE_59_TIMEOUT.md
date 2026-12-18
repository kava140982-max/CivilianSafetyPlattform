# Triage der 59 Mutation-Survivors und des Timeouts

**Triage-Stand:** 18.12.2026
**Festgeschriebener Scope:** `e1685d463dbaa1783a506efd76229675aee6cd49` (`main`)
**Baseline:** Python 3.12; `pytest -q`: **253 passed, 2 subtests passed**.
**Ausgangslauf auf Baseline:** Mutmut 3.10.0, **970 Mutationen: 910 killed, 59 survived, 1 timeout**. Der saubere Lauf reproduzierte die damaligen Zahlen der Repo-Notiz exakt. Referenzbericht: `mutation_evidence/full_mutmut_current_2026-12-18.md`.
**Aktueller Nachlauf nach Regressionstests:** **970 total, 950 killed, 19 survived, 1 timeout, 0 suspicious**. Die Produktionsdateien blieben unverändert. Die Triage unten erklärt die ursprünglichen 59 Survivor-Diffs und den damaligen Timeout; der aktuelle Reststatus steht nach den sechs Zehnergruppen.

## Ergebnis in Kürze

Die Ausgangstriage identifizierte Lücken an Sicherheitsgrenzen, numerischen Verträgen, Ausgabeformen und Diagnosen. Nach GO ergänzte Tests töten die betreffenden Validierungs-, Kandidaten-, Ausgabeform-/Dtype-, JSON-, Toleranz- und Demo-Mutanten im aktuellen Nachlauf. Zwei spezifische Grid-Dtype-Grenzfälle bleiben offen. Unter den 19 Survivors sind die übrigen 17 als äquivalent oder wahrscheinlich äquivalent eingeordnet. Der einzige Timeout bleibt ein separates Performance-Gate: sein Mutant ersetzt räumliche Zellschlüssel durch einen gemeinsamen Bucket.

Nach GO wurden Regressionstests für P0–P2 ergänzt. Sie töten 40 der ursprünglichen Survivor-Mutationen. Die verbliebenen Formatierungs-, dtype-Inferenz-, Demo-, Eigenwert-/Index- und konservativ redundanten Grid-Mutationen sind in den Einzelfalltabellen als äquivalent oder begrenzte offene Numerikfrage eingeordnet. Der alleinige aktuelle Timeout bleibt ein Performance-Gate.

## Zehnergruppe 1 – JSON, Dynamics-Fehlermeldung, Außenquadrat

| Mutant | Diff-Klasse | Triage / Invariante | Priorität / nächster Nachweis |
|---|---|---|---|
| `production_pipeline.x::SafetyDecision::to_json__mutmut_4` | `state`-Key wird `XXstateXX` | JSON-Schema muss exakt den fachlichen `state`-Key liefern und keine unerwarteten Zusatzfelder. | **Testlücke, mittel.** `json.loads`, exakte Schlüsselmenge, Enum-Wert prüfen. |
| `...to_json__mutmut_5` | `state`-Key wird `STATE` | Wie oben; String-Suche nach `REVIEW` sichert den Key nicht. | **Testlücke, mittel.** |
| `...to_json__mutmut_7` | `indent=2` → `None` | Gleiche JSON-Werte; nur Whitespace weicht ab. | **Äquivalent**, sofern kein bytegenauer Formatvertrag besteht. |
| `...to_json__mutmut_9` | `indent` entfällt | Gleiche JSON-Werte; anderes Layout. | **Äquivalent** unter gleicher Annahme. |
| `...to_json__mutmut_10` | `indent=2` → `3` | Gleiche JSON-Werte; anderes Layout. | **Äquivalent** unter gleicher Annahme. |
| `production_pipeline.x_validate_dynamics__mutmut_4` | Typzweig wirft `ValueError(None)` | Typverletzung von `tolerance` muss sauber und gegebenenfalls stabil diagnostiziert werden. Vorhandener Test deckt vorwiegend negative numerische Toleranz ab. | **Diagnostik-Testlücke, niedrig/mittel.** String, `None`, bool testen. |
| `...validate_dynamics__mutmut_5` | Diagnose mit `XX` | Gleiche Diagnoseinvariante. | **Diagnostik-Testlücke.** Regex vollständig verankern. |
| `...validate_dynamics__mutmut_6` | Diagnose in Großbuchstaben | Gleiche Diagnoseinvariante. | **Diagnostik-Testlücke.** |
| `production_pipeline.x__square_outer_polygon__mutmut_9` | `dtype=float` → `None` | Zentrum und Radius werden vorher zu `float`; NumPy inferiert im normalen Vertrag denselben Float-Dtype. | **Wahrscheinlich äquivalent.** Koordinaten/Dtype kurz absichern; kein Sicherheitsdefekt erkennbar. |
| `...square_outer_polygon__mutmut_11` | `dtype`-Argument entfernt | Gleiche Inferenz wie oben. | **Wahrscheinlich äquivalent.** |

## Zehnergruppe 2 – Demo-Fixtures und Zeitgrenze

| Mutant | Diff-Klasse | Triage / Invariante | Priorität / nächster Nachweis |
|---|---|---|---|
| `production_pipeline.x_demo_inputs__mutmut_1` | Default `n=4` → `5` | Demo-Ausgabegröße ändert sich; Produktionspipeline nicht direkt. | **Demo-Vertrag ungesichert, niedrig.** Nur testen, falls Defaultfixture stabil sein soll. |
| `...demo_inputs__mutmut_4` | x-Positionen laufen rückwärts statt vorwärts | Ändert nur Demo-Geometrie; Abstand bleibt 60 m. | **Demo-Fixture-Testlücke, niedrig.** |
| `...demo_inputs__mutmut_6` | x-Offset `-100` → `-101` | Ändert Demo-Koordinaten, nicht die Sicherheitslogik. | **Demo-Fixture-Testlücke, niedrig.** |
| `...demo_inputs__mutmut_8` | x-Abstand `60` → `61` | Ändert Demo-Geometrie. | **Demo-Fixture-Testlücke, niedrig.** |
| `...demo_inputs__mutmut_9` | y `100` → `101` | Ändert Demo-Geometrie. | **Demo-Fixture-Testlücke, niedrig.** |
| `...demo_inputs__mutmut_13` | Velocity `dtype=float` → `None` | Null-Array wird weiterhin float inferiert. | **Äquivalent** im aktuellen Python-/NumPy-Vertrag. |
| `...demo_inputs__mutmut_15` | Velocity-Dtype-Argument entfällt | Ebenfalls float inference. | **Äquivalent** im aktuellen Vertrag. |
| `...demo_inputs__mutmut_23` | Kovarianz `[1,1]` → `[2,1]` | Ändert Demo-Unsicherheit und somit daraus abgeleitete Reichweite. | **Demo-Fixture-Testlücke, niedrig.** Prüfen, ob das Beispiel bewusst Identitätskovarianz verspricht. |
| `...demo_inputs__mutmut_24` | Kovarianz `[1,1]` → `[1,2]` | Wie oben. | **Demo-Fixture-Testlücke, niedrig.** |
| `realtime_reachability.x_batch_reachability__mutmut_78` | Zeitcheck `t.size > 1` → `>= 1` | Bei einem Element ist `np.diff(t)` leer, `any` falsch; keine Verhaltensänderung. | **Äquivalent** für endliche 1-D-Einzelzeitpunkte. |

## Zehnergruppe 3 – Reachability und Validierung in `broad_phase_pairs`

| Mutant | Diff-Klasse | Triage / Invariante | Priorität / nächster Nachweis |
|---|---|---|---|
| `realtime_reachability.x_batch_reachability__mutmut_201` | Sichtbarkeits-Floor `1` → `2` | Bei `visibility_m < 2` liegt `1000/visibility` weit über der `min(...,4)`-Kappung; Floor-Änderung beeinflusst den Faktor nicht. | **Äquivalent** wegen vorheriger Obergrenzen-Kappung. |
| `...x_batch_reachability__mutmut_222` | Eigenwertindex `-1` → `+1` | Bei zwei Eigenwerten ist `+1` der letzte Eintrag, also dasselbe Maximum wie `-1`. | **Äquivalent** für 2×2-Kovarianzen. |
| `realtime_reachability.x_broad_phase_pairs__mutmut_8` | Radii-Dtype `float64` → inferiert | Implizite Zahlenkonvertierung statt festem Float64-Vertrag. Große Ganzzahlen/Objekttypen können sich numerisch anders verhalten. | **Numerischer Vertrags-Test fehlt, mittel.** Integer-/Float-/Grenzwertinputs prüfen. |
| `...broad_phase_pairs__mutmut_10` | Radii-Dtype-Argument entfällt | Wie oben. | **Numerischer Vertrags-Test fehlt, mittel.** |
| `...broad_phase_pairs__mutmut_11` | Endlichkeits-/Negativprüfung `or` → `and` | Negative oder nichtendliche Radien können einzeln die Validierung passieren. | **Echte Validierungslücke, hoch.** Negativradius, NaN und Inf je separat abweisen. |
| `...broad_phase_pairs__mutmut_12` | Endlichkeit für Zentren/Radien verknüpft sich mit `and` | Ein nichtendliches Zentrum oder ein nichtendlicher Radius allein kann durchrutschen. | **Echte Validierungslücke, hoch.** Beide Fehlerquellen unabhängig testen. |
| `...broad_phase_pairs__mutmut_13` | Shape-Prüfungen durch `and` verknüpft | Formfehler kann trotz gültigem anderem Array in den Rechenpfad gelangen. | **Echte Validierungslücke, hoch.** Zentren- und Radii-Form getrennt variieren. |
| `...broad_phase_pairs__mutmut_33` | negative-Radius-Prädikat wird `np.any(None)` | In geprüftem NumPy ist `np.any(None)` false; negative Radien werden damit nicht zurückgewiesen. | **Echte Validierungslücke, hoch.** `radii < 0` einzeln prüfen. |
| `...broad_phase_pairs__mutmut_34` | `< 0` → `<= 0` | Gültiger Nullradius wird fälschlich abgewiesen. | **Grenzfall-/Verfügbarkeitslücke, mittel.** Nullradius muss angenommen werden. |
| `...broad_phase_pairs__mutmut_36` | Fehlermeldung → `None` | Werteverhalten bleibt für gültige Eingabe gleich; nur Diagnosequalität ändert sich. | **Diagnostik-Testlücke, niedrig**, falls Meldung stabiler Vertrag ist. |

## Zehnergruppe 4 – weitere Paarprüfungen und Beginn `broad_phase_grid`

| Mutant | Diff-Klasse | Triage / Invariante | Priorität / nächster Nachweis |
|---|---|---|---|
| `realtime_reachability.x_broad_phase_pairs__mutmut_37` | Fehlertext mit `XX` | Nur Diagnose bei invalidem Input. | **Diagnostik-Testlücke, niedrig.** |
| `...broad_phase_pairs__mutmut_38` | Fehlertext Großbuchstaben | Nur Diagnose. | **Diagnostik-Testlücke, niedrig.** |
| `...broad_phase_pairs__mutmut_52` | `einsum`-Achsenbezeichner lowercase → uppercase | Alle wiederholten Labels werden konsistent umbenannt; Produkt/Summe identisch. | **Äquivalent.** |
| `...broad_phase_pairs__mutmut_77` | Ergebnis-Dtype `int64` → inferiert | Nichtleere Listen von Python-Ints inferieren meist int64; leere Listen inferieren float64. | **Rückgabe-Dtype-Lücke, mittel.** Leeres und nichtleeres Ergebnis auf Form und int64 prüfen. |
| `...broad_phase_pairs__mutmut_79` | Dtype-Argument entfällt | Gleiche Dtype-Risikoanalyse; leere Ergebnisform ist kritischer Grenzfall. | **Rückgabe-Dtype-Lücke, mittel.** |
| `...broad_phase_pairs__mutmut_81` | `.reshape(-1,3)` → `.reshape(-2,3)` | Unter NumPy 2.5.5 funktionieren beide Formen für leere und nichtleere Arrays identisch. | **Äquivalent im gemessenen NumPy.** Versionsübergreifend nicht separat verifiziert. |
| `realtime_reachability.x_broad_phase_grid__mutmut_8` | Radii-Dtype `float64` → inferiert | Wie Paarfunktion; kann Rundung/Overflow von Ganzzahlradien beeinflussen. | **Numerischer Vertrags-Test fehlt, mittel.** |
| `...broad_phase_grid__mutmut_10` | Radii-Dtype-Argument entfällt | Wie oben. | **Numerischer Vertrags-Test fehlt, mittel.** |
| `...broad_phase_grid__mutmut_12` | Zentren-/Radii-Endlichkeitsprüfungen `or` → `and` | Nur ein nichtendliches Array kann die Validierung passieren. | **Echte Validierungslücke, hoch.** Zentren und Radien unabhängig auf NaN/Inf prüfen. |
| `...broad_phase_grid__mutmut_13` | Shape- und Endlichkeitslogik durch `and` verändert | Mismatched Radii-Shape bei endlichen Daten kann akzeptiert werden. | **Echte Validierungslücke, hoch.** Radii-Shape-Fehler isoliert testen. |

## Zehnergruppe 5 – Grid-Formen, Nullradius und Zellgröße

| Mutant | Diff-Klasse | Triage / Invariante | Priorität / nächster Nachweis |
|---|---|---|---|
| `realtime_reachability.x_broad_phase_grid__mutmut_14` | Shape2-/Radii-Shape-Prüfung mit `and` verknüpft | Falsche Koordinatendimension bei sonst passender Radii-Form kann Validierung umgehen; downstream unpacking kann fehlschlagen. | **Formvalidierungslücke, hoch.** `(N,K,3)` separat abweisen. |
| `...broad_phase_grid__mutmut_15` | `ndim != 3 or` → `and` | 2-D-Inputs können zu `shape[2]`-IndexError führen oder invalides Shape passieren lassen. | **Formvalidierungslücke, hoch.** 2-D, 4-D und leere Dimensionsfälle mit kontrolliertem `ValueError` prüfen. |
| `...broad_phase_grid__mutmut_30` | negative Prüfung `<0` → `<=0` | Nullradien sind gültige Punktmengen, werden aber abgewiesen. | **Grenzfall-/Verfügbarkeitslücke, mittel.** Zero-radius input. |
| `...broad_phase_grid__mutmut_32` | Formfehlerdiagnose → `None` | Nur Diagnosetext. | **Diagnostik-Testlücke, niedrig.** |
| `...broad_phase_grid__mutmut_33` | Formfehlerdiagnose mit `XX` | Nur Diagnosetext. | **Diagnostik-Testlücke, niedrig.** |
| `...broad_phase_grid__mutmut_34` | Formfehlerdiagnose Großbuchstaben | Nur Diagnosetext. | **Diagnostik-Testlücke, niedrig.** |
| `...broad_phase_grid__mutmut_42` | Leeres Resultat `int64` → inferiert | Leeres Array bleibt `(0,3)`, wird aber float64 statt int64. | **Ausgabe-Dtype-Lücke, mittel.** Leeres Array auf int64 prüfen. |
| `...broad_phase_grid__mutmut_44` | `dtype` entfällt bei leerem Ergebnis | Gleiche Dtype-Abweichung. | **Ausgabe-Dtype-Lücke, mittel.** |
| `...broad_phase_grid__mutmut_53` | Default `cell_size`-Untergrenze `1` → `2` | Größere Zellen fügen höchstens zusätzliche Bucket-Ko-Belegungen hinzu; abschließender exakter Disk-Test und Set-Deduplizierung halten dieselbe Kandidatenmenge. Laufzeit kann sich ändern. | **Semantisch äquivalent** für Ergebnis; Performance nicht benchmarkt. |
| `...broad_phase_grid__mutmut_60` | `cell_size <= 0` → `< 0` | `cell_size=0` passiert Validierung und führt bei Division/Floor zu unkontrolliertem Fehler. | **Fehlerpfad-/Robustheitslücke, mittel/hoch.** Nullzelle explizit mit `ValueError` ablehnen. |

## Zehnergruppe 6 – Grid-Laufzeit und Rückgabegrenzen, einschließlich Timeout

| Mutant | Diff-Klasse | Triage / Invariante | Priorität / nächster Nachweis |
|---|---|---|---|
| `realtime_reachability.x_broad_phase_grid__mutmut_62` | Zellgrößen-Diagnose → `None` | Nur Diagnose bei invalidem Zellmaß. | **Diagnostik-Testlücke, niedrig.** |
| `...broad_phase_grid__mutmut_63` | Zellgrößen-Diagnose mit `XX` | Nur Diagnose. | **Diagnostik-Testlücke, niedrig.** |
| `...broad_phase_grid__mutmut_64` | Zellgrößen-Diagnose Großbuchstaben | Nur Diagnose. | **Diagnostik-Testlücke, niedrig.** |
| `...broad_phase_grid__mutmut_92` | x-Range-Ende `x1+1` → `x1+2` | Fügt jedem Objekt eine zusätzliche Zellschicht hinzu; kein möglicher Kandidat wird verloren, exakte Distanz filtert weiterhin. Mehr Arbeit/Speicher möglich. | **Ergebnis-semantisch äquivalent**, Performance-Mehrkosten ungemessen. |
| `...broad_phase_grid__mutmut_98` | y-Range-Ende `y1+1` → `y1+2` | Gleicher Effekt in y-Richtung. | **Ergebnis-semantisch äquivalent**, Performance-Mehrkosten ungemessen. |
| `...broad_phase_grid__mutmut_108` | `if i == j: continue` → `break` | Die Liste pro Bucket enthält jeden Objektindex höchstens einmal; das Self-Pair kann aus den späteren Einträgen nicht auftreten. | **Äquivalent unter der internen Bucket-Invariante.** |
| `...broad_phase_grid__mutmut_124` | finale Kandidaten `int64` → inferiert | Nichtleere Python-Int-Tupel inferieren typischerweise int64; leerer Satz wird float64. | **Rückgabe-Dtype-Lücke, mittel.** Empty/nonempty dtype prüfen. |
| `...broad_phase_grid__mutmut_126` | finales Dtype-Argument entfällt | Gleiche leere Ergebnisabweichung. | **Rückgabe-Dtype-Lücke, mittel.** |
| `...broad_phase_grid__mutmut_129` | `.reshape(-1,3)` → `.reshape(-2,3)` | Im geprüften NumPy 2.5.5 sind beide Shapes/Dtypes für empty und nonempty gleich. | **Äquivalent im gemessenen NumPy.** Versionen nicht vollständig geprüft. |
| `...broad_phase_grid__mutmut_100` | `buckets.setdefault((gx,gy),[])` → `setdefault(None,[])` (**Timeout**) | Alle Objekte landen in einem gemeinsamen Bucket; dadurch werden viel mehr Paarvergleiche und Set-Zugriffe nötig. Der exakte Diskfilter schützt die Ergebnisinvariante, nicht jedoch Laufzeit/Realtime-Budget. | **Timeout / Performance-Blocker bis geprüft.** Separater reproduzierbarer Sparse-Cloud-Benchmark mit festen N/Zeitschichten, Laufzeitgrenze und Referenzvergleich nötig; keinen weiteren Vollrun als Ersatz für diesen Beleg werten. |

## Status der Regressionen und verbleibende Arbeit

1. **P0 – Broad-Phase-Eingabegrenzen: ergänzt.** `test_broad_phase_rejects_each_invalid_shape_or_radius_with_exact_diagnostic` prüft getrennt ungültige Formen, nichtendliche Zentren und Radien sowie negative Radien. Grid-Zellgrößen `0`, negativ, `NaN` und `Inf` werden separat geprüft. Der Nachlauf tötet die dazugehörigen Mutationen.
2. **P0 – Kandidatenvollständigkeit: ergänzt.** Seeded Paardaten werden gegen ein unabhängiges Brute-Force-Orakel geprüft; Grid-Kandidaten werden über fünf Zellgrößen auf Superset-Vollständigkeit verglichen. Der Nachlauf tötet die relevanten Form-/Validierungsmutanten. Weitere fachlich repräsentative Ziel-/Grenzfälle können ergänzen, sofern sie im Einsatzbereich liegen.
3. **P1 – Ergebnisform und Dtype: ergänzt.** Leere und nichtleere Kandidatenarrays werden für beide Funktionen auf `(M,3)` und `int64` geprüft. Große Integer-Radien werden für `broad_phase_pairs` geprüft; der entsprechende Grid-Grenzfall bleibt offen.
4. **P1 – Grid-Dtype-Grenzfall: offen.** Mutanten `broad_phase_grid__mutmut_8` und `_10` lassen die Float64-Normalisierung entfallen. Ein isolierter Test mit großem `cell_size` kann den Integer-Überlauf prüfen, ohne Milliarden Buckets zu erzeugen; der Eingabebereich ist fachlich zu spezifizieren und der Test gegen Original und Mutant zu bestätigen.
5. **P1 – Timeout-Mutant: offenes Performance-Gate.** Für `_100` ist ein reproduzierbarer Sparse-Cloud-Benchmark mit festem `N/K`, Laufzeit-/Speichergrenze und Ergebnisoracle erforderlich. Produktionscode nicht anhand eines einzelnen Mutmut-Timeouts ändern.
6. **P2 – Ausgabe, Diagnose und Demo: ergänzt.** Exakte JSON-Schlüssel/-Werte, nichtnumerische `tolerance`-Typen und Demo-Fixturewerte werden geprüft. Bytegenaue JSON-Formatierung bleibt absichtlich ungebunden, solange kein Verbraucher sie verlangt.

## Baseline und Grenzen

- Vollständiger Baseline-Testsatz auf sauberem `e1685d4`: **253 passed, 2 subtests passed**.
- Aktuelle Gesamtsuite nach Regressionsergänzungen: **286 passed, 2 subtests passed**.
- Aktueller Mutmut-Voll-Lauf: **970 total, 950 killed, 19 survived, 1 timeout, 0 suspicious**. Der ursprüngliche Voll-Lauf lag bei 910/59/1.
- Die gezielten Zehnergruppenläufe waren Vorab-Triage und sind nicht mit dem aktuellen vollständigen Mutationsergebnis gleichzusetzen.
- Die kleine NumPy-Semantikprobe wurde mit NumPy 2.5.5 ausgeführt; frühere/andere unterstützte NumPy-Versionen wurden nicht getestet.
- Diese Triage klassifiziert Mutationen, sie beweist keine Sicherheit, Vollständigkeit oder Realzeitfähigkeit des Systems. Insbesondere bleiben die numerischen Sicherheitsannahmen, Bedrohungsgrenzen und Zielhardware-Performance außerhalb dieses Mutationsnachweises.

## Aktueller Reststatus nach Regressionstests

Die nachstehenden 19 Mutationen überleben die aktuelle Testsuite. Die Klassifikation folgt dem jeweiligen Diff und der Invariante; Mutmut-Status allein macht einen Survivor nicht zu einem Defekt.

| Aktueller Mutant | Ergebnis und Einordnung |
|---|---|
| `production_pipeline.x::SafetyDecision::to_json__mutmut_7`, `_9`, `_10` | **Survived, äquivalent:** nur Einrückung/Whitespace ändert sich; JSON-Werte und Schema bleiben gleich, sofern kein bytegenauer Formatvertrag gilt. |
| `production_pipeline.x__square_outer_polygon__mutmut_9`, `_11` | **Survived, wahrscheinlich äquivalent:** explizites Float-Dtype wird entfernt; Eingaben werden im normalen Vertrag bereits zu Float normalisiert. |
| `production_pipeline.x_demo_inputs__mutmut_13`, `_15` | **Survived, äquivalent im aktuellen NumPy-Vertrag:** Entfernung der expliziten Float-Dtype-Angabe beim Demo-Array. |
| `realtime_reachability.x_batch_reachability__mutmut_78` | **Survived, äquivalent:** Einzelzeitpunkt erzeugt leeres `diff`; zusätzliche Größenbedingung ändert den endlichen Ein-Element-Fall nicht. |
| `...x_batch_reachability__mutmut_201` | **Survived, äquivalent:** Sichtbarkeits-Floor liegt unter einer späteren Kappung; Faktor bleibt unverändert. |
| `...x_batch_reachability__mutmut_222` | **Survived, äquivalent:** bei zwei Eigenwerten adressieren `-1` und `+1` das letzte Element. |
| `realtime_reachability.x_broad_phase_pairs__mutmut_52`, `_81` | **Survived, äquivalent im geprüften NumPy:** konsistente Umbenennung von `einsum`-Achsen; `reshape(-2,3)` liefert die gleichen geprüften Formen wie `reshape(-1,3)`. |
| `realtime_reachability.x_broad_phase_grid__mutmut_8`, `_10` | **Survived, offene Grenzwertfrage:** Entfernen der expliziten Float-Konvertierung bei Radien. Paarfunktion hat einen Regressionstest für große Integer; derselbe riesige Wert ist im Grid wegen Mutationen der Zellgrenzen ein ungeeigneter Vollkampagnen-Test und bleibt dort unbelegt. |
| `...x_broad_phase_grid__mutmut_53` | **Survived, Ergebnis-semantisch äquivalent:** geänderte Untergrenze für Zellgröße kann mehr Buckets belegen; exakter Endfilter hält Kandidatenresultate gleich. Performance nicht gemessen. |
| `...x_broad_phase_grid__mutmut_92`, `_98` | **Survived, ergebnis-semantisch äquivalent:** zusätzliche Zellschicht in x/y erzeugt höchstens mehr Kandidatenarbeit; Endfilter hält Ergebnis gleich. Ressourcenmehrkosten nicht gemessen. |
| `...x_broad_phase_grid__mutmut_108` | **Survived, äquivalent unter Bucket-Invariante:** `break` statt `continue` beim Selbstpaar; jeder Objektindex kommt je Bucket höchstens einmal vor. |
| `...x_broad_phase_grid__mutmut_129` | **Survived, äquivalent im geprüften NumPy 2.5.5:** `reshape(-2,3)` gegenüber `reshape(-1,3)`; andere unterstützte NumPy-Versionen nicht geprüft. |
| `realtime_reachability.x_broad_phase_grid__mutmut_100` | **Timeout, offenes Performance-Gate:** gemeinsamer Bucket für alle Objekte steigert Paarvergleiche und Set-Zugriffe. Kandidatenkorrektheit wird separat gefiltert; Realtime-/Skalierungsbudget bleibt unbewiesen. Erforderlich ist ein reproduzierbarer Sparse-Cloud-Benchmark mit fester Größe, Laufzeitgrenze und Referenzvergleich. |

Release-Checks meldeten `PASS` für Struktur/Provenienz und reproduzierbare SBOM; sie prüfen Format und Integrität, nicht Sicherheit oder Produktionsreife. Die Regressionserweiterungen wurden in Commit `ffe7ccb` auf `main` veröffentlicht; diese Status- und Metadatenkorrekturen sind eine Folgeaktualisierung. Produktionslogik wurde nicht geändert.
