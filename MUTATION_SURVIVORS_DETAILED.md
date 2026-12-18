# Detailbericht: aktuelle Mutation-Survivors

**Stand:** 18.12.2026
**Scope laut Triage:** `e1685d463dbaa1783a506efd76229675aee6cd49` (`main`)
**Referenz:** [`MUTATION_TRIAGE_59_TIMEOUT.md`](MUTATION_TRIAGE_59_TIMEOUT.md)

## Ergebnisfazit

Die beigelegten erfolgreichen Einzelfallanalysen umfassen genau die **19 aktuell überlebenden Mutanten**. Die IDs wurden gegen den Abschnitt „Aktueller Reststatus nach Regressionstests“ der Mutationstriage abgeglichen: keine der 19 Survivor-IDs fehlt, keine ist doppelt gezählt. Der getrennte Timeout-Mutant `realtime_reachability.x_broad_phase_grid__mutmut_100` gehört **nicht** zu diesen 19 Survivors und wird hier nicht als Einzelfall neu analysiert. Seine Triage steht in [`MUTATION_TRIAGE_59_TIMEOUT.md`](MUTATION_TRIAGE_59_TIMEOUT.md); die vertiefte Ursachen- und Fix-Untersuchung steht in [`MUTATION_TIMEOUT_INVESTIGATION.md`](MUTATION_TIMEOUT_INVESTIGATION.md).

Unter den gelieferten Einzelfallergebnissen sind **keine fehlgeschlagenen Fälle** verzeichnet (`Fehler: []`). Das bedeutet nur, dass für diese Auswertung keine fehlgeschlagenen Einzelfallanalysen mitgeteilt wurden; es ist kein zusätzlicher Testlauf und keine unabhängige Reproduktion. Die Mutationstriage nennt als Gesamtstatus 970 Mutationen, 950 killed, 19 survived, 1 timeout, 0 suspicious. Sie berichtet außerdem 286 passed und 2 subtests passed für die Regressionstestsuite; diese Resultate werden hier nur als Triage-Angaben wiedergegeben.

Die Survivors sind überwiegend semantisch äquivalente Darstellungs-, Dtype-Inferenz-, Index- oder redundante Grid-Mutationen. Die zwei offenen Grenzwertfragen bei `broad_phase_grid` (Mutanten `_8` und `_10`) sind dagegen **nicht als äquivalent belegt** und verdienen gezielte Prüfung. Bei einigen äquivalenten Mutanten bestehen optionale Vertrags-/Versionsnachweise, jedoch sind solche Nachweis- oder Dokumentationslücken nicht automatisch echte funktionale Testlücken.

## Vollständige 19-Zeilen-Tabelle

| # | Mutant-ID | Diff / Invariante | Risiko und Einordnung | Konkreter Testvorschlag |
|---:|---|---|---|---|
| 1 | `production_pipeline.x::SafetyDecision::to_json__mutmut_7` | `json.dumps(..., indent=2)` ändert sich in der Einrückung. Invariante: geparstes JSON-Schema und Werte bleiben gleich, einschließlich `state` als Enum-String und `actuator_command: null`. | **Äquivalent**, sofern kein bytegenauer Verbraucher-/Formatvertrag existiert. Kein fachliches Entscheidungsrisiko belegt; niedriges, bedingtes Integrationsrisiko bei Rohbytevergleich, Hash/Signatur oder Snapshot-Vertrag. | Parserbasiert `json.loads(decision.to_json())` mit vollständigem erwarteten Dict vergleichen. Keine Einrückungsassertion ohne dokumentierten Bytevertrag. Beispiel siehe Testskizze A. |
| 2 | `production_pipeline.x::SafetyDecision::to_json__mutmut_9` | Entfernung von `indent=2`; nur Whitespace/Layout ändert sich. Invariante: derselbe JSON-Payload nach Parsing. | **Äquivalent** unter derselben Annahme wie `_7`; keine belegte semantische Lücke. | Derselbe vollständige Payload-Test wie `_7`; er soll bei unterschiedlichem Layout bestehen. |
| 3 | `production_pipeline.x::SafetyDecision::to_json__mutmut_10` | `indent=2` → `indent=3`; JSON-Werte und Schlüsselschema bleiben nach Parsing gleich. | **Äquivalent** unter derselben Annahme; niedriges bedingtes Rohtext-Kompatibilitätsrisiko, kein belegter Consumer. | Derselbe parserbasierte Payload-Test. Eine Byteformatprüfung erst nach Nachweis und Dokumentation eines solchen Vertrags. |
| 4 | `production_pipeline.x__square_outer_polygon__mutmut_9` | `dtype=float` → `None`. Zentrum und Radius werden vorher zu Python-`float` normalisiert. Invariante: `(4,2)`-Float-Array mit den vier äußeren Quadrat-Ecken. | **Wahrscheinlich äquivalent** im üblichen Python-/NumPy-Vertrag; kein konkretes Geometrie- oder Sicherheitsrisiko belegt. Direkter Hilfsfunktionstest fehlt, aber er wird den Mutanten voraussichtlich nicht töten. | Für `center=[2,-1], radius=3`: Form `(4,2)`, `dtype == np.dtype(float)` und Ecken `[[-1,-4],[5,-4],[5,2],[-1,2]]` prüfen. |
| 5 | `production_pipeline.x__square_outer_polygon__mutmut_11` | Dtype-Argument entfernt. Vorherige Float-Normalisierung soll Float-Dtype inferieren; Ecken und Geometrie bleiben unverändert. | **Bedingt/wahrscheinlich äquivalent**; keine belegte echte Sicherheitslücke. Nicht eigenständig über alle NumPy-Versionen nachgewiesen. | Direkter Test mit Integer-Center und Integer-Radius, Form/Dtype/Ecken prüfen. Test sichert den Outputvertrag und soll beide Varianten bestehen. |
| 6 | `production_pipeline.x_demo_inputs__mutmut_13` | Entfernt `dtype=float` beim Nullarray der Demo-Geschwindigkeiten. Invariante: Form `(n,2)`, Nullwerte und im üblichen NumPy-Default Float-Dtype. | **Äquivalent** im aktuellen NumPy-Vertrag; Demo-Fixture-Risiko gering, kein Produktions-Sicherheitsrisiko belegt. | Im vorhandenen Demo-Fixture-Test zusätzlich `velocities.dtype == np.dtype(float)` prüfen, falls Dtype Teil des Demo-Vertrags ist. Der Test sollte Baseline und Mutant bestehen. |
| 7 | `production_pipeline.x_demo_inputs__mutmut_15` | Dtype-Argument bei `np.zeros((n,2))` entfällt. NumPy-Default inferiert im üblichen Vertrag Float64 wie explizites `float`. | **Äquivalent** im gegenwärtigen NumPy-Vertrag. Eine fehlende Dtype-Assertion wäre allenfalls Vertragsdokumentation, keine nachgewiesene Verhaltenslücke. | Wie `_13`: im Default-Fixture-Test Form, Nullwerte und optional Float-Dtype prüfen; keine Mutantentötung erwarten. |
| 8 | `realtime_reachability.x_batch_reachability__mutmut_78` | Zeitgrößenprüfung `t.size > 1` → `>= 1`. Für genau einen endlichen Zeitwert ist `np.diff(t)` leer und `np.any(np.diff(t) <= 0)` falsch. | **Äquivalent** für gültige endliche 1-D-Zeitfolgen, insbesondere Einzelzeitpunkt; ungültige Zeitdomänen werden separat abgewiesen. Keine verhaltensrelevante Lücke belegt. | Direkter `batch_reachability`-Test mit `times=np.array([0.0])`, einer Position und positiver-definiter Kovarianz; erwartete Shapes und endliche Radien prüfen. Test dokumentiert Vertrag, unterscheidet Mutant nicht. |
| 9 | `realtime_reachability.x_batch_reachability__mutmut_201` | Sichtbarkeits-Floor `1` → `2`. Für `visibility_m < 2` wird der Quotient in beiden Fällen durch `min(...,4)` auf 4 gekappt; ab 2 bleibt der Nenner unverändert. | **Äquivalent** durch algebraische Neutralisierung der Änderung. Keine zusätzliche Entscheidungs-/Sicherheitswirkung dieses Mutanten belegt. | Optional Grenzwerttest bei `visibility_m=1.5` und `2.0` mit erwarteten Radien; dokumentiert die Kappungsformel, sollte Baseline und Mutant bestehen. |
| 10 | `realtime_reachability.x_batch_reachability__mutmut_222` | Eigenwertindex `-1` → `+1`; `eigvalsh` gibt bei 2×2-Matrizen zwei sortierte Eigenwerte, und beide Indizes adressieren den letzten/größten. | **Äquivalent** für die validierte 2×2-Domäne; keine Index-bezogene Testlücke. | Optional nichtdiagonale SPD-Kovarianz mit Eigenwerten 1 und 3 verwenden und Radius gemäß Max-Eigenwertformel prüfen. Beide Indizes liefern denselben Wert. |
| 11 | `realtime_reachability.x_broad_phase_pairs__mutmut_52` | Konsistente Umbenennung der `einsum`-Achsenlabels in Großbuchstaben. Invariante: quadrierte euklidische Distanz je Zeit und Objektpaar; die Kontraktion bleibt gleich. | **Äquivalent**; kein mutantenbezogenes Risiko. Vorhanden ist laut gelieferten Ergebnissen ein seeded Vergleich mit unabhängigem Brute-Force-Orakel. | Kein zusätzlicher Test nötig, um diesen Mutanten zu töten. Bestehenden Oracle-Test beibehalten; optional minimalen Kontakt-/Nichtkontaktfall ergänzen. |
| 12 | `realtime_reachability.x_broad_phase_pairs__mutmut_81` | `.reshape(-1,3)` → `.reshape(-2,3)`. Triage berichtet gleiche Shapes/Dtypes für leere und nichtleere Ergebnisse in NumPy 2.5.5. Invariante: `(M,3)`-Triplets. | **Äquivalent in der geprüften NumPy-Umgebung**, nicht versionsübergreifend bewiesen. Bestehende Form-/Dtype-Tests decken die aktuelle Umgebung ab. | Keine redundante Assertion als Mutantentöter. Bestehende Tests in der tatsächlich unterstützten NumPy-Matrix ausführen, wenn Mehrversionssupport Vertragsbestandteil ist. |
| 13 | `realtime_reachability.x_broad_phase_grid__mutmut_8` | Entfernung expliziter `dtype=np.float64`-Konvertierung für `radii`. Invariante: Radien vor Zellgrenzen, Addition und Distanzarithmetik als Float64 behandeln; große Integer könnten sonst anders gerechnet/überlaufen. | **Offene Grenzwertfrage, nicht als äquivalent belegt.** Mittleres numerisches Vertragsrisiko; konkrete Auswirkungen und zulässiger Eingabebereich sind nicht belegt. | Isolierter Grid-Test mit zwei Zentren, `radii=np.array([[2**62],[2**62]], dtype=np.int64)`, großem `cell_size` zur Vermeidung massenhafter Buckets; exakt erwartetes Paar bzw. Vergleich zum Float64-Orakel. Vor Aufnahme Baseline und Mutant ausführen. |
| 14 | `realtime_reachability.x_broad_phase_grid__mutmut_10` | Dtype-Argument bei `np.asarray(radii, dtype=np.float64)` entfernt. Invariante: Float64-Normalisierung vor Radiusaddition, Quadrierung und Zellindexarithmetik. | **Offene Grenzwertfrage / echte, bedingte Testlücke**, keine Äquivalenz belegt. Potenzielles mittleres Risiko: Integer-Überlauf könnte Kandidatenauslassung bewirken; Abhängigkeit von zulässigen Inputs und NumPy-Verhalten bleibt offen. | Gezielt `centers=[[[0,0]],[[1e10,0]]]`, `radii=int64([[2**62],[2**62]])`, `cell_size=1e20`; erwartet wird Paar `(0,0,1)`. Die große Zelle hält die Zellbelegung klein. Test vor Aufnahme gegen Mutant bestätigen. |
| 15 | `realtime_reachability.x_broad_phase_grid__mutmut_53` | Default-Zellgrößen-Untergrenze `1` → `2`. Andere Bucketeinteilung kann Mehrarbeit erzeugen; exakter abschließender Diskfilter hält das Ergebnis gleich. | **Ergebnis-semantisch äquivalent** laut Triage; Laufzeit-/Speicheräquivalenz nicht belegt. Keine funktionale Testlücke nachgewiesen; Ressourcenrisiko ungemessen. | Optional Default- (`cell_size=None`) gegen unabhängiges paarweises Disk-Orakel testen. Separater Benchmark statt Timing-Assertion in Unit-Tests, falls Realtimebudget festgelegt ist. |
| 16 | `realtime_reachability.x_broad_phase_grid__mutmut_92` | X-Zellbereich `x1+1` → `x1+2`, also zusätzliche X-Zellschicht. Kein Kandidat wird dadurch entfernt; exakter Filter soll falsche Kandidaten aussortieren. | **Ergebnis-semantisch äquivalent**, Ressourcen-/Laufzeitmehrkosten nicht gemessen. Kein Ergebnisdefekt belegt. | Zwei-Objekt-Test mit festem `cell_size`, unabhängiges Disk-Orakel und Gleichheit `grid == exact`; zusätzliches Performanceprofil separat, keine fragile Timing-Pytest-Assertion. |
| 17 | `realtime_reachability.x_broad_phase_grid__mutmut_98` | Y-Zellbereich `y1+1` → `y1+2`, zusätzliche Y-Zellschicht. Endfilter unverändert. | **Ergebnis-semantisch äquivalent** unter gültigen endlichen Eingaben; mögliches, nicht quantifiziertes Laufzeit-/Speicherrisiko. Nicht mit Timeout `_100` gleichzusetzen. | Gezielter Zellgrenzen-/Tangentialkontakt-Test mit `cell_size=1.0`; `exact_pairs <= grid_pairs` und erwartetes Tripel prüfen. Für Kosten separat Benchmark. |
| 18 | `realtime_reachability.x_broad_phase_grid__mutmut_108` | Self-Pair-Zweig `continue` → `break`. Die intern aufgebaute Bucket-Liste enthält jeden Objektindex je Bucket höchstens einmal; nach dem Self-Pair gibt es keinen späteren gleichen Index, dessen Abbruch ein anderes Paar überspringen könnte. | **Äquivalent unter der aktuellen Bucket-Invariante.** Kein reales gültiges Eingabebeispiel für die Mutationstötung belegt; künstliche Duplikatlisten würden interne unmögliche Zustände testen. | Kein Mutation-Killer-Test empfohlen. Optional zwei überlappende Objekte in einem Bucket und erwartetes Paar testen; dokumentiert Ergebnis, unterscheidet aber nicht `break`/`continue`. Invariante bei Änderungen der Bucket-Befüllung erneut prüfen. |
| 19 | `realtime_reachability.x_broad_phase_grid__mutmut_129` | `.reshape(-1,3)` → `.reshape(-2,3)`. Triage berichtet gleiche leere/nichtleere Formen und Dtypes in NumPy 2.5.5. | **Äquivalent in geprüfter NumPy-Version**, aber andere unterstützte Versionen nicht separat verifiziert. Vorhandene Form-/Dtype-Tests sind auf der geprüften Umgebung ausreichend. | Keine redundante lokale Testassertion als Mutantentöter. Bestehenden Empty-/Nonempty-Formtest in der deklarierten NumPy-Kompatibilitätsmatrix ausführen. |

## Priorisierte Abdeckungslücken

### P0 – Sicherheitsrelevante Eingabe- und Kandidateninvarianten

Die mitgelieferten 19 Survivor-Fälle enthalten keine überlebenden P0-Validierungsmutanten; die Triage beschreibt solche ursprünglich offenen Mutationen als durch Regressionen getötet. Als fortlaufende Release-Abdeckung sollten die bestehenden Tests dennoch für `broad_phase_pairs` und `broad_phase_grid` unabhängig prüfen: falsche Zentren- und Radien-Shapes; Nichtendlichkeit von `centers` allein und `radii` allein (`NaN`, `Inf`); negative Radien; bei Grid zusätzlich `cell_size` gleich null, negativ, `NaN` und `Inf`. Erwartung: kontrollierter `ValueError`, keine zufälligen `IndexError`, `TypeError` oder Überläufe.

Ebenfalls P0 ist die Kandidatenvollständigkeit: seeded und gezielte Fälle mit negativen Koordinaten, Zellgrenzen, Tangentialkontakt, heterogenen sowie Nullradien und variabler Zellgröße müssen gegen ein unabhängiges paarweises Brute-Force-Orakel geprüft werden. Für Grid gilt mindestens `exact_pairs <= grid_pairs`; wo der API-Vertrag den exakten Paaroutput verlangt, zusätzlich `grid_pairs == exact_pairs` nach exaktem Endfilter.

### P1 – Offene numerische Verträge und strukturierte Rückgaben

Die beiden offenen Grid-Radienmutationen `_8` und `_10` zuerst isoliert klären: Float64-Normalisierung bei großen Integern ist ein klarer Codevertragshinweis, aber zulässiger Wertebereich und tatsächliches Verhalten des Mutanten müssen experimentell bestätigt werden. Der bereits genannte Test für `broad_phase_pairs` ersetzt keinen Grid-Test.

Weiterhin die Ausgabeinvarianten für leere und nichtleere Kandidatenarrays absichern: Form `(M,3)`, `int64`, Triplet-Semantik. Die Triage berichtet diese früheren Dtype-Mutationen als durch aktuelle Tests getötet; sie sind nicht Teil der hier verbliebenen 19. Bei deklarierter NumPy-Mehrversionsunterstützung die bestehenden `reshape(-2,3)`-Survivors in der Supportmatrix prüfen, nicht mit einem redundanten Test in nur einer Umgebung.

### P2 – Optionale Vertragsdokumentation und nichtfunktionale Nachweise

Parserbasierte Vollständigkeit der `SafetyDecision`-JSON-Werte kann den vorhandenen Test ergänzen; kein bytegenauer Layoutvertrag sollte ohne Verbraucherbeleg eingeführt werden. Optionale direkte Vertragsassertionen für `_square_outer_polygon`, Demo-Fixture-Dtypes sowie Sichtbarkeits-/Eigenwert-Randfälle dokumentieren Invarianten, sind aber für die jeweilige äquivalente Mutation keine Fehlerdetektoren.

Für die konservativ redundanten Grid-Mutationen `_53`, `_92` und `_98` reichen Ergebnistests nicht aus, um Aufwand zu beurteilen. Nur wenn ein Realtime-/Ressourcenbudget spezifiziert ist, ist ein deterministischer, reproduzierbarer Benchmark mit Zielgröße, Datenverteilung, Zielhardware, Zeit-/Speichergrenze und Ergebnisvergleich sinnvoll. Der separate Timeout `_100` bleibt gemäß bestehender Triage ein eigenes Performance-Gate.

## Präzise pytest-ähnliche Testskizzen

Die folgenden Skizzen sind Vorschläge, keine Behauptung, dass sie hier ausgeführt wurden. Sie setzen die Namen/Signaturen der gelieferten Beispiele voraus und können an Imports/Fixtures der Repositorytests angepasst werden.

### A. JSON-Semantik ohne Formatbindung

```python
def test_safety_decision_json_has_complete_semantic_payload():
    decision = _safe_review("synthetic")
    assert json.loads(decision.to_json()) == {
        "state": "REVIEW",
        "human_review_required": True,
        "actuator_command": None,
        "reasons": ["synthetic"],
        "checked_pairs": 0,
        "solver_unknown_pairs": 0,
        "model_invalid_objects": [],
        "proof_records": [],
    }
```

### B. Äußeres Quadrat – Werte/Form/Dtype

```python
def test_square_outer_polygon_returns_expected_float_corners():
    actual = _square_outer_polygon(np.array([2.0, -1.0]), 3.0)
    expected = np.array([[-1., -4.], [5., -4.], [5., 2.], [-1., 2.]])
    assert actual.shape == (4, 2)
    assert actual.dtype == np.dtype(float)
    np.testing.assert_array_equal(actual, expected)
```

### C. Grid-Radien-Normalisierung – offener Grenzwertfall

```python
def test_grid_normalizes_large_integer_radii_before_pair_arithmetic():
    centers = np.array([[[0.0, 0.0]], [[1.0e10, 0.0]]])
    radii = np.array([[2**62], [2**62]], dtype=np.int64)
    actual = {tuple(map(int, row)) for row in
              broad_phase_grid(centers, radii, cell_size=1.0e20)}
    assert actual == {(0, 0, 1)}
```

Dieser Test ist gezielt, muss aber gegen Baseline und Mutant ausgeführt werden. Falls `2**62` außerhalb des spezifizierten Eingabebereichs liegt, ist stattdessen ein fachlich zulässiger Grenzwert zu definieren und zu testen; ein unzulässiger Wert sollte kontrolliert zurückgewiesen werden.

### D. Grid-Ergebnis gegen unabhängiges Paarorakel

```python
def exact_pairs_for_one_time(centers, radii):
    expected = set()
    for i in range(centers.shape[1]):
        for j in range(i + 1, centers.shape[1]):
            delta = centers[0, i] - centers[0, j]
            if float(delta @ delta) <= float((radii[0, i] + radii[0, j]) ** 2):
                expected.add((0, i, j))
    return expected


def test_grid_default_matches_exact_pair_oracle():
    centers = np.array([[[0., 0.], [2.5, 0.], [20., 0.]]])
    radii = np.array([[1.25, 1.25, 0.]])
    actual = {tuple(map(int, row)) for row in broad_phase_grid(centers, radii)}
    assert actual == exact_pairs_for_one_time(centers, radii)
```

### E. Einzelner endlicher Reachability-Zeitpunkt

```python
def test_batch_reachability_accepts_one_finite_time():
    centers, radii = batch_reachability(
        np.array([[1.0, 2.0]]), np.array([[3.0, 4.0]]),
        np.array([np.eye(2)]), np.array([0.0]), np.array([0.0]),
        q=1.0, object_radius_m=0.0, model_margin_m=0.0,
    )
    assert centers.shape == (1, 1, 2)
    assert radii.shape == (1, 1)
    assert np.all(np.isfinite(radii))
```

### F. Sichtbarkeitskappung – optionaler Formelvertrag

```python
def test_visibility_floor_change_is_neutralized_by_cap():
    p = np.zeros((1, 2)); v = np.zeros((1, 2))
    cov = np.array([np.eye(2)]); times = np.array([0.0]); accel = np.zeros(1)
    for visibility, factor in ((1.5, 5.0), (2.0, 501.0)):
        _, radii = batch_reachability(
            p, v, cov, times, accel, visibility_m=visibility, q=1.0,
            object_radius_m=0.0, model_margin_m=0.0,
        )
        np.testing.assert_allclose(radii, np.sqrt(factor))
```

Diese zusätzlichen C–F-Skizzen sind keine Behauptung, dass eine Mutation dadurch stirbt. Insbesondere sollten äquivalente Mutanten nicht künstlich durch Assertions auf Implementierungsdetails getötet werden.

## Äquivalente Mutanten gegenüber echten bzw. offenen Lücken

**Als äquivalent im jeweiligen benannten Vertrag eingeordnet:** JSON-Indentierung `_7/_9/_10` (parserbasierter Vertrag); Demo-Nullarray-Dtype `_13/_15`; Einzelzeitbedingung `_78`; Sichtbarkeits-Floor `_201`; Eigenwertindex `_222`; konsistente `einsum`-Labelumbenennung `_52`; `reshape(-2,3)` `_81/_129` in der geprüften NumPy-Version; konservative Zellgrößen-/Range-Erweiterungen `_53/_92/_98` bezüglich Ergebnis; `break` statt `continue` `_108` unter der eindeutigen Bucket-Mitgliedschaft. Bei JSON, NumPy-Mehrversionsverhalten und Grid-Ressourcen ist die genannte Begrenzung Teil der Einstufung, nicht stillschweigend universelle Äquivalenz.

**Wahrscheinlich äquivalent, aber nur begrenzt nachgewiesen:** `_square_outer_polygon__mutmut_9` und `_11`, da die Float-Normalisierung vor NumPy-Inferenz liegt. Für beide fehlt ein direkter Hilfsfunktionstest; es ist jedoch kein abweichendes Ergebnis der Mutation belegt.

**Echte/offene Testlücke:** `broad_phase_grid__mutmut_8` und `_10` bleiben die einzigen der 19, die ausdrücklich als offene numerische Grenzwertfrage und nicht als äquivalent eingeordnet sind. Die offene Behauptung ist eng: Dtype-Inferenz großer Integer-Radien im Grid-Rechenpfad ist isoliert zu prüfen; ein Fehler im Betrieb oder tatsächliche Kandidatenauslassung ist damit noch nicht nachgewiesen.

**Keine Survivor-IDs erfinden:** Die Triage erwähnt weitere frühere Mutationen, insbesondere P0-Validierung, Ausgabe-Dtype und Diagnosefälle, die durch ergänzte Regressionen getötet wurden. Sie gehören nicht in diese 19-Zeilen-Survivor-Tabelle und sind hier nicht als aktuell überlebend dargestellt.

## Grenzen / NOT TESTED

- Die Einzelfallresultate und die bestehende Triage wurden als gelieferte Evidenz übernommen; für diesen Bericht wurden weder Pytest noch Mutmut erneut ausgeführt.
- Für die 19 Fälle wurden keine externen API-Verbraucher, bytegenauen JSON-Verträge, Integrationspfade oder Produktionsdeployments untersucht.
- Die behaupteten Äquivalenzen gelten nur in den jeweils ausdrücklich genannten Domänen/Annahmen. NumPy-Versionen außer der in der Triage genannten 2.5.5 wurden nicht vollständig geprüft.
- Kein Zielhardwareprofil oder Nachweis eines Realtimebudgets wurde erstellt. Der einmalige lokale Benchmark und die offene Einordnung von Timeout-Mutant `_100` stehen in [`MUTATION_TIMEOUT_INVESTIGATION.md`](MUTATION_TIMEOUT_INVESTIGATION.md); der Timeout gehört nicht als zusätzliche Zeile unter die 19 Survivors.
- Mutationstests und vorgeschlagene Assertions belegen für sich weder Safety, Vollständigkeit, numerische Robustheit noch Produktionsreife des Gesamtsystems.
