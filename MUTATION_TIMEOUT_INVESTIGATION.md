# Untersuchung des Mutmut-Timeouts in `broad_phase_grid`

## Befund

Der einzige Timeout im aktuellen vollständigen Mutmut-Lauf ist `realtime_reachability.x_broad_phase_grid__mutmut_100`. Dieser Mutant ersetzt den zusammengesetzten Zellschlüssel `(gx, gy)` durch den konstanten Schlüssel `None`. Dadurch landen alle Agenten eines Zeitschritts im selben Bucket.

Aktueller Kampagnenstand: Mutmut 3.10.0, Python 3.12, **970 Mutationen: 950 killed, 19 survived, 1 timeout, 0 suspicious**. Die unveränderte Produktionsfunktion verwendet weiterhin `buckets.setdefault((gx, gy), [])`. Die Gesamtsuite nach Regressionsergänzungen läuft mit **284 passed, 2 subtests passed**. Das Timeout ist ein Mutationsbefund und kein beobachteter Laufzeitfehler der Produktionsversion.

## Warum der Mutant langsam wird

`broad_phase_grid` verarbeitet jeden Zeitschritt separat. Für jede Scheibe berechnet die Funktion den Zellenbereich ihres umschließenden Rechtecks und fügt den Agenten in alle berührten Zellen ein. Anschließend vergleicht sie Paare innerhalb jedes Buckets und prüft die exakte Distanz.

Mit `(gx, gy)` bleibt die Paararbeit von der räumlichen Verteilung abhängig. Bei räumlich dünnen Daten entstehen kleine Buckets. Die Kosten orientieren sich grob an der Summe `Σ |Bucket|·(|Bucket|-1)/2`, zuzüglich Zellbelegung und Set-Deduplizierung.

Mit dem konstanten Schlüssel `None` gibt es genau einen Bucket mit `N` Indizes je Zeitschritt. Die Funktion prüft dann bis zu `K·N·(N-1)/2` Paare, auch wenn die Agenten weit auseinander liegen. Der exakte Distanzfilter hält die Kandidatensemantik grundsätzlich aufrecht. Er verhindert aber nicht die quadratische Arbeit. Mutmut meldet deshalb einen Timeout während der Tests.

## Einordnung des Nachweises

Der Mutant ist ein gezielter Performance-Gegner. Die aktuelle Testsuite prüft Kandidatenvollständigkeit und Randbedingungen, enthält aber keinen stabilen, quantitativen Skalierungsvertrag für dünn besetzte Grid-Daten. Der Mutmut-Timeout zeigt, dass diese Mutante unter dem Kampagnen-Zeitlimit zu langsam war. Er misst weder die Laufzeit der unveränderten Produktionsfunktion noch die Zielhardware oder ein definiertes Echtzeitbudget.

Ein einmaliger lokaler Mikrobenchmark der unveränderten Funktion nutzte Python 3.12, `K=1`, Zellgröße `1.0`, Radius `0.5` und Agenten im Abstand von `10.0`. Bei `N=500`, `N=1.000` und `N=2.000` wurden jeweils null Paare in **0,0031 s**, **0,0059 s** und **0,0117 s** geliefert. Das ist ein Baseline-Indiz für diesen synthetischen Fall, keine wiederholte Statistik und kein Zielhardware- oder Realtime-Nachweis. Der mutierte Quellstand wurde nach dem Lauf nicht erneut ausgeführt; die Mutanteneinstufung stammt aus der abgeschlossenen Mutmut-Kampagne.

Die passende Invariante lautet: Bei gleicher Eingabe darf die Grid-Implementierung keine exakten Kandidaten verlieren; zugleich muss eine dünn besetzte Wolke mit wachsendem `N` deutlich weniger Paarprüfungen verursachen als ein globaler Ein-Bucket-Scan. Für dicht belegte Buckets oder stark überlappende Scheiben ist quadratische Paararbeit im schlechtesten Fall weiterhin möglich.

## Korrektur, falls der Defekt in echten Quellcode gelangt

Die kleinste Korrektur ist, den Zellschlüssel wieder aus beiden Koordinaten zu bilden:

```python
buckets.setdefault((gx, gy), []).append(i)
```

Das entspricht dem derzeitigen Produktionscode. Deshalb wurde keine Produktionsänderung vorgenommen. Ein Algorithmuswechsel oder ein künstlicher Timeout-Workaround in Mutmut wäre für diesen Befund nicht gerechtfertigt.

Falls Messungen auf echten Eingaben weiterhin zu langsam sind, sollte die Optimierung datenbasiert erfolgen:

1. Zellbelegung und Kandidatenpaare pro Zeitschritt instrumentieren. So lässt sich unterscheiden, ob Kosten durch viele Agenten je Zelle, sehr große Radien oder übermäßige Zellbelegung entstehen.
2. Zellgröße gegen repräsentative Dichten und Radien benchmarken. Größere Zellen senken Einfügekosten, können aber die Zahl der Paarvergleiche erhöhen.
3. Für Scheiben mit ungewöhnlich großem Radius einen separaten Pfad prüfen, statt sie in sehr viele Zellen einzutragen. Die Änderung muss weiterhin alle tangentialen und überlappenden Kandidaten erhalten.
4. Doppelte Paarprüfungen über mehrere gemeinsam belegte Zellen reduzieren, etwa durch kanonische Zellenzuordnung oder ein geeignetes Paar-Deduplizierungsverfahren. Speicherkosten und Worst-Case-Verhalten sind mitzuerfassen.
5. Kandidatenmengen vor und nach jeder Optimierung gegen einen unabhängigen Brute-Force-Oracle vergleichen.

## Empfohlene Testabdeckung

**Deterministischer CI-Test:** Kleine, dünn besetzte synthetische Wolke mit festen Koordinaten, Radius und Seed. Prüfen, dass alle exakten Paare im Grid-Ergebnis vorkommen und dass der Ausgabevertrag `(M, 3)`/`int64` erhalten bleibt. Dieser Test schützt Korrektheit, nicht Skalierung.

**Skalierungsbenchmark außerhalb der schnellen Unit-Suite:** Zwei oder mehr Größen derselben dünn besetzten Eingabefamilie messen. Zeiten, `N`, `K`, Radiusverteilung, Zellgröße, Python-/NumPy-Version und Hardware protokollieren. Eine Laufzeitgrenze erst nach Messung der Referenzumgebung festlegen; feste Millisekundenwerte ohne Hardwarebezug wären fragil.

**Bevorzugte deterministische Performance-Metrik:** Wenn ein privater Paarenumerator oder ein testbarer Zähler eingeführt wird, die Anzahl erzeugter Kandidaten-/Distanzprüfungen für dünne Daten gegen eine lineare oder anderweitig begründete Obergrenze prüfen. Das vermeidet eine wall-clock-Assertion. Eine solche Instrumentierung wäre eine separate Produktionscodeänderung und sollte nur bei echtem Bedarf eingeführt werden.

**Dichter Worst Case:** Separater Test mit bewusst überlappenden Scheiben. Er dokumentiert, dass die Paarmenge selbst quadratisch werden kann und verhindert eine unrealistische Forderung nach subquadratischem Verhalten für jeden Input.

## Abschlussstatus

Der aktuelle Quellcode enthält den korrekten zweidimensionalen Bucket-Schlüssel. Der Timeout bleibt als offenes Performance-Gate für eine belastbare, zielhardwarebezogene Skalierungsmessung dokumentiert. Er erfordert keine unmittelbare Änderung der Produktionssemantik.
