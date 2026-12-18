# Mutation-Survivor-Klassifikation – Hardening v3

**Stand:** 18.12.2026  
**Scope:** aktueller Python-Kernstand nach den Broad-Phase-Regressionen

## Klassifikation

| Gruppe | Fälle | Status | Maßnahme |
|---|---:|---|---|
| JSON-Layout | 3 | semantisch äquivalent | Parserbasierten JSON-Vertrag testen; kein Bytevertrag ohne Verbraucher behaupten |
| Float-Dtype-Inferenz bei normalisierten Eingaben | 4 | wahrscheinlich äquivalent | Große-Integer-Regressionsfälle für Paar- und Grid-Pfad vorhanden |
| Demo-/Fixture-Dtype | 2 | äquivalent im NumPy-Vertrag | Fixture-Werte und Shapes sind getestet |
| Einzelzeitpunkt, Sichtbarkeitsgrenze, Eigenwertindex | 3 | äquivalent unter dem API-Vertrag | Randfälle dokumentiert |
| Einsum-/Reshape-Varianten | 3 | äquivalent in der unterstützten NumPy-Umgebung | Ergebnisform und `int64` werden geprüft |
| Konservative Grid-Erweiterungen | 3 | ergebnisäquivalent, Performance separat | Multi-Profil-Benchmark misst Kostenindikatoren |
| Selbstpaar-`break`/`continue` | 1 | äquivalent unter eindeutiger Bucket-Invariante | Bucket-Mitgliedschaft bleibt Teil des Codevertrags |
| Shared-Bucket-Timeout | 1 | Performance-Mutant, nicht Ergebnis-Mutant | Sparse-/Dense-/Boundary-Benchmark mit quadratischer Arbeitsuntergrenze |

## Entscheidungsregeln

Ein Survivor wird nicht allein wegen seines Mutmut-Status als Defekt behandelt. Er wird entweder durch einen unterscheidenden Test getötet, als semantisch äquivalent innerhalb eines expliziten Vertrags klassifiziert oder als Performance-/Versionsrisiko mit reproduzierbarem Nachweis geführt.

Die Broad-Phase-Grenze ist jetzt explizit: `broad_phase_grid` muss nach dem exakten Filter dieselben sortierten `int64`-Tripel liefern wie `broad_phase_pairs`. Der Benchmark prüft diese Gleichheit über mehrere Profile und Objektgrößen. Der gemeinsame-Bucket-Mutant bleibt absichtlich aus der Produktionslogik entfernt; sein quadratischer Arbeitsaufwand wird als Referenzgröße ausgewiesen.

## Noch nicht behauptet

Diese Klassifikation beweist weder allgemeine Sicherheit noch Echtzeitfähigkeit. NumPy-Kompatibilität gilt nur für die im Projekt unterstützte Umgebung. Hardware-, Speicher- und Produktionslasten müssen separat validiert werden.
