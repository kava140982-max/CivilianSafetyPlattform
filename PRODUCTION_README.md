# Fail-Closed Production Pipeline Prototype

Dieser Prototyp verbindet Modellvalidierung, dynamische Reachability, Broad Phase, Sweep Margin und optionale Z3-Verifikation. Er arbeitet ausschließlich mit Empfehlungen und erzeugt keine Aktuatorbefehle.

## Zustände

- `PASS`: Alle geprüften konservativen Außenmengen sind disjunkt und Z3 liefert für alle Kandidaten `UNSAT`.
- `REVIEW`: Z3 liefert `UNKNOWN` oder ein Timeout tritt auf. Eine automatische Freigabe ist ausgeschlossen.
- `MODEL_INVALID`: Ein Objekt verletzt deklarierte Geschwindigkeits- oder Beschleunigungsgrenzen.
- `COLLISION_POSSIBLE`: Z3 findet einen gemeinsamen Punkt in konservativen gesweepten Außenmengen.
- `FAIL_CLOSED`: Eingabe-, Numerik- oder Reachability-Fehler. Das System stoppt sicher.

## Installation

```bash
python3 -m pip install numpy z3-solver
```

SciPy ist optional für die KD-Tree-Broad-Phase:

```bash
python3 -m pip install scipy
```

## Ausführung

```bash
python3 production_pipeline.py
python3 -m unittest -v test_production_pipeline.py
```

## Fail-Closed-Regeln

Eine dynamische Schrankenverletzung wird vor der Reachability-Berechnung erkannt. Das Ergebnis ist `MODEL_INVALID`; es darf nicht mit einer größeren Toleranz stillschweigend akzeptiert werden.

Ein Z3-Timeout wird vom Verifier als `UNKNOWN` behandelt. Die Pipeline übersetzt dies deterministisch in `REVIEW`. `UNKNOWN` darf nie als `PASS` interpretiert werden.

Ein Fehler in JSON, Numerik, Kovarianz, Matrixdimensionen oder Reachability führt zu `FAIL_CLOSED` mit menschlicher Prüfung.

## Vollständiger Ablauf

```text
Sensor-/Szenarioeingang
  -> Schema- und Typprüfung
  -> endliche Zahlen und positive Kovarianzen
  -> Prüfung von Geschwindigkeit und Beschleunigung
  -> MODEL_INVALID bei Grenzverletzung
  -> vektorisierte Reachability
  -> Broad Phase
  -> Sweep-Margin-Außenpolygone
  -> Z3-Verifikation kritischer Kandidaten
  -> PASS / REVIEW / COLLISION_POSSIBLE / FAIL_CLOSED
```

## Gültigkeitsbereich des mathematischen Beweises

`PASS` bedeutet nicht, dass die reale Welt kollisionsfrei ist. Es bedeutet, dass innerhalb der deklarieren Dynamikgrenzen, Sensorunsicherheiten, Zeitintervalle und konservativen Außenapproximationen keine Überschneidung nachgewiesen wurde. Werden diese Modellannahmen verletzt, entsteht `MODEL_INVALID` und nicht `PASS`.

Für reale Systeme sind zusätzlich Hardware-Fail-Safes, unabhängige Sensoren, menschliche Freigaben, Zeitstempel-Synchronisierung, Audit-Logs und eine formale Gefahrenanalyse erforderlich.
