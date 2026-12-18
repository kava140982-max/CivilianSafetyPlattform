# API-Vertrag: Reachability und Broad Phase

Dieser Vertrag beschreibt den numerischen und strukturellen Vertrag der Python-Kernfunktionen. Er gilt für den synthetischen Forschungsbenchmark und ist keine Zusicherung für reale Sensorik, Echtzeitbetrieb oder zertifizierte Sicherheit.

## Eingaben

`centers` muss ein endliches NumPy-kompatibles Array der Form `(N, K, 2)` sein. `N` ist die Objektanzahl, `K` die Anzahl der Zeitschichten. `radii` muss dieselbe Zeit-/Objektform `(N, K)` besitzen, endlich und nichtnegativ sein. Nullradien sind gültig und modellieren Punktmengen.

`broad_phase_grid` akzeptiert zusätzlich `cell_size=None` oder ein endliches, strikt positives numerisches Zellmaß. Bei `None` wird ein konservatives Zellmaß aus dem maximalen Radius abgeleitet. Ungültige Shapes, `NaN`, `Inf`, negative Radien und ungültige Zellmaße führen kontrolliert zu `ValueError` mit der stabilen Diagnose aus dem Modul.

`batch_reachability` erwartet endlich normierbare Zustände, positive-definite Kovarianzen, nichtnegative Zeiten in nicht fallender Reihenfolge und nichtnegative Modellgrenzen. Leere, nichtendliche oder nichtmonotone Zeitvektoren sind fail-closed ungültig.

## Numerik

Die Funktionen normalisieren `centers` und `radii` am Eingangsrand zu `float64`. Das ist der definierte Rechenvertrag für Zellgrenzen, Abstände, Radienaddition und Quadratbildung. Eingaben außerhalb des fachlich zulässigen numerischen Bereichs müssen vor dem Aufruf begrenzt oder kontrolliert zurückgewiesen werden; der Vertrag behauptet keine beliebige Ganzzahl- oder Float-Überlaufresistenz.

## Rückgaben

`broad_phase_pairs` und `broad_phase_grid` liefern ein Array der Form `(M, 3)` und Dtype `int64`. Jede Zeile ist ein Tripel `(time_index, object_i, object_j)` mit `object_i < object_j`. Für keine Treffer wird ein leeres Array mit Form `(0, 3)` und Dtype `int64` geliefert.

`broad_phase_pairs` liefert exakt alle überlappenden konservativen Disk-Paare. `broad_phase_grid` darf intern zusätzliche Kandidaten erzeugen, muss nach dem exakten Diskfilter aber dasselbe Ergebnis liefern wie das unabhängige Paar-Oracle. Für jede zulässige Eingabe gilt daher:

```text
broad_phase_grid(centers, radii) == broad_phase_pairs(centers, radii)
```

Die Ausgabe ist deterministisch sortiert. Selbstpaare werden nie ausgegeben.

## Fehler- und Sicherheitsgrenzen

Ein Fehler, ein Solver-`UNKNOWN`, ein Timeout, eine ungültige Eingabe oder ein nicht beweisbarer Zustand darf nicht als automatische Freigabe interpretiert werden. Die Produktionsebene muss solche Zustände in `REVIEW` oder `FAIL_CLOSED` überführen. Die Broad-Phase-Funktionen selbst enthalten keine Aktuator- oder Steuerbefehle.

## Testnachweis

Der Vertrag wird durch gezielte Regressionstests, deterministische Multi-Seed-Cross-Checks, Property-Tests und den reproduzierbaren Benchmark unter `scripts/benchmark_broad_phase_grid.py` geprüft. Benchmarkzeiten sind Entwicklungsindikatoren; sie sind nicht als hardwareunabhängige Echtzeitgrenzen zu lesen.
