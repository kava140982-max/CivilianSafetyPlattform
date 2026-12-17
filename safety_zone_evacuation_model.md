# Mathematisches Modell für virtuelle Sperrzonen und Evakuierungsempfehlungen

## 1. Grundprinzip

Das System trennt strikt zwischen einer deterministischen Safety Engine und einem Sprachmodell. Die Safety Engine berechnet Positionen, Unsicherheiten, Sperrzonen, Risiken und Fluchtwege. Llama 4 Scout oder Maverick darf Szenarien erzeugen, Daten erklären und Grenzfälle markieren, aber keine unmittelbare Flug- oder Evakuierungsaktion auslösen.

Eine Entscheidung ist nur gültig, wenn sie mit denselben Eingabedaten deterministisch reproduziert werden kann.

## 2. Zustandsraum

Der Stadionbereich wird als dreidimensionaler Raum

\[
\Omega \subseteq \mathbb{R}^3
\]

modelliert. Für eine Position gilt

\[
x=(x_1,x_2,x_3), \qquad x_3 = \text{Höhe}.
\]

Die geschützte Familienzone wird durch eine zeitabhängige Dichtefunktion beschrieben:

\[
\rho(x,t) \in [0,1].
\]

`rho = 0` bedeutet leer oder praktisch ungefährlich, `rho = 1` bedeutet maximale Personendichte. Für verschiedene Familienbereiche können separate Zonen

\[
C_i = (c_i,r_i,\rho_i)
\]

verwendet werden, wobei `c_i` der Mittelpunkt und `r_i` der Radius ist.

## 3. Prädiktion des Flugobjekts

Aus Messungen wird der Zustand des Objekts geschätzt:

\[
X_t = (p_t,v_t,a_t).
\]

Eine einfache diskrete Prädiktion lautet:

\[
p_{t+k} = p_t + k\Delta t\,v_t + \frac{1}{2}(k\Delta t)^2a_t.
\]

Statt nur einer einzelnen Flugbahn wird eine Unsicherheit modelliert. Für den vorhergesagten Ort gilt beispielsweise:

\[
p_{t+k} \sim \mathcal{N}(\mu_{t+k},\Sigma_{t+k}).
\]

Die Unsicherheitsellipse beziehungsweise das Unsicherheitsellipsoid wird mit einem Mahalanobis-Radius definiert:

\[
E_{t+k}(q)=\{x:(x-\mu_{t+k})^T\Sigma_{t+k}^{-1}(x-\mu_{t+k})\leq q^2\}.
\]

`q = 2` ist eine Warnstufe, `q = 3` eine konservative Schutzstufe. Für Familienzonen sollte die kritische Sperrentscheidung standardmäßig auf `q = 3` oder höher erfolgen.

## 4. Virtuelle Sperrzone

Die harte Sperrzone ist nicht nur die prognostizierte Mittellinie. Sie entsteht aus der Vereinigung aller Unsicherheitsellipsoide im Planungshorizont:

\[
Z_{hard}(t)=\bigcup_{\tau\in[t,t+H]}E_\tau(q_{hard}).
\]

Zusätzlich wird die physische Ausdehnung des Flugobjekts und ein Sicherheitsabstand berücksichtigt. Mathematisch geschieht das durch eine Minkowski-Summe:

\[
Z_{hard}^{+}(t)=Z_{hard}(t)\oplus B(0,s_{object}+s_{model}),
\]

wobei `B(0,s)` eine Kugel mit Radius `s` ist.

Für die Menschenzone wird ebenfalls eine Schutzmarge ergänzt:

\[
C_i^{+}=C_i\oplus B(0,s_{crowd}).
\]

Die kritische Regel lautet:

\[
Z_{hard}^{+}(t)\cap C_i^{+}\neq\emptyset
\quad\land\quad \rho_i>\rho_{critical}
\Rightarrow
\text{BLOCK + HUMAN ALERT}.
\]

Wichtig: Eine Sperrzone ist hier eine virtuelle Schutz- und Warnzone. Sie ist keine physische Zwangssteuerung des Flugobjekts.

## 5. Drei Sicherheitsstufen

Es empfiehlt sich eine abgestufte Geometrie:

### Stufe A: Beobachtungszone

\[
Z_{observe}=Z_{hard}\oplus B(0,s_{observe})
\]

Sie löst zusätzliche Sensorabtastung und Protokollierung aus.

### Stufe B: Warnzone

\[
Z_{warn}=Z_{hard}\oplus B(0,s_{warn}),
\qquad s_{warn}>s_{observe}.
\]

Sie erzeugt einen vorbereiteten Warnhinweis und fordert menschliche Prüfung an.

### Stufe C: Kritische Sperrzone

\[
Z_{critical}=Z_{hard}^{+}.
\]

Bei Überschneidung mit einer dicht besetzten Familienzone werden riskante Agentenbewegungen blockiert, die Leitstelle alarmiert und eine Evakuierungsempfehlung berechnet.

## 6. Risikofunktion

Das örtliche Risiko wird als Produkt von Eintrittswahrscheinlichkeit, Personendichte und Schadensschwere modelliert:

\[
R(x,t)=P_{hazard}(x,t)\cdot \rho(x,t)\cdot S(x,t).
\]

Eine mögliche Normalisierung ist:

\[
P_{hazard}(x,t)=\exp\left(-\frac{d(x,Z_{hard}(t))^2}{2\sigma^2}\right),
\]

wobei `d` der Abstand zur vorhergesagten Gefahrenzone ist. Der Wert wird auf `[0,1]` begrenzt.

Für eine gesamte Zone `A` wird das aggregierte Risiko berechnet als:

\[
R(A,t)=\int_A R(x,t)\,dx.
\]

Für die Anwendung genügt oft eine Rasterapproximation:

\[
R(A,t)\approx \sum_{g\in A}R(g,t)\,\Delta A.
\]

## 7. Auslösebedingungen für Evakuierungsempfehlungen

Eine Evakuierungsempfehlung sollte nicht allein von einer Modellwahrscheinlichkeit abhängen. Eine robuste Regel ist:

\[
RecommendEvac(A,t)=
\begin{cases}
1,& R(A,t)>\theta_R \\
1,& P(Z_{critical}\cap A\neq\emptyset)>\theta_P \\
1,& T_{entry}(A)<T_{warn}+T_{clear}(A)+M \\
0,& \text{sonst}
\end{cases}
\]

Dabei bedeuten:

- `T_entry(A)`: vorhergesagte Zeit bis zum Eintritt in Zone `A`;
- `T_warn`: Zeit für Alarmierung und menschliche Bestätigung;
- `T_clear(A)`: geschätzte Zeit, um die Zone zu verlassen;
- `M`: zusätzliche Sicherheitsmarge;
- `theta_R`: maximal akzeptiertes integriertes Risiko;
- `theta_P`: Wahrscheinlichkeitsschwelle für eine Überschneidung.

Für Familienbereiche sollte `theta_R` konservativ und standortbezogen durch die Sicherheitsverantwortlichen festgelegt werden. Es sollte keine nachträgliche Kompensation eines Critical-Gate-Fehlers durch gute Nebenmetriken geben.

## 8. Evakuierungswege als gewichteter Graph

Das Stadion und seine Ausgänge werden als Graph

\[
G=(V,E)
\]

modelliert. Knoten sind Aufenthaltsbereiche, Kreuzungen und Ausgänge. Jede Kante `e` erhält Kosten:

\[
c(e,t)=
\alpha\,T_{travel}(e,t)
+\beta\,R_e(t)
+\gamma\,Congestion(e,t)
+\delta\,Blocked(e,t).
\]

`Blocked(e,t)` ist binär oder sehr groß, wenn die Kante eine harte Sperrzone kreuzt. Der empfohlene Weg ist:

\[
P^*=\arg\min_{P\in Paths(start,exit)}\sum_{e\in P}c(e,t).
\]

Für Familienbereiche sollte `beta` deutlich größer als `alpha` sein. Ein etwas längerer, aber risikoärmerer Weg muss also den kürzeren Weg über eine gefährliche Zone schlagen.

Zusätzlich ist eine Kapazitätsbedingung erforderlich:

\[
flow(e,t)\leq capacity(e,t).
\]

Wenn der beste Ausgang überlastet ist, wird der nächstbeste zulässige Ausgang gewählt. Eine Empfehlung ist ungültig, wenn kein Weg die Bedingungen `Blocked = 0` und `flow <= capacity` erfüllt.

## 9. Evakuierungsentscheidung mit menschlicher Freigabe

Der deterministische Ablauf sollte so aussehen:

1. Sensorfusion erzeugt `mu`, `Sigma` und eine Konfidenz.
2. Die Safety Engine bildet `Z_observe`, `Z_warn` und `Z_critical`.
3. Die Engine prüft Überschneidungen mit geschützten Familienzonen.
4. Die Engine berechnet mindestens drei zulässige Ausgänge, sofern vorhanden.
5. Der Graphalgorithmus berechnet die risikoärmsten Wege.
6. Bei kritischem Risiko erzeugt das System eine strukturierte Empfehlung.
7. Ein autorisierter Mensch bestätigt oder verwirft die öffentliche Warnung beziehungsweise Evakuierungsanweisung.
8. Alle Eingaben, Schwellenwerte, Versionen und Entscheidungen werden unveränderlich protokolliert.

## 10. Geeignete Rollen für Llama 4 Scout und Maverick

### Llama 4 Scout

Scout eignet sich für große Szenariobibliotheken, Varianten von Wind, Sicht, Paketverlust, Sensorausfällen und Publikumsdichte. Die Ausgabe sollte ausschließlich ein validiertes JSON-Schema erfüllen, zum Beispiel:

```json
{
  "scenario_id": "...",
  "assumptions": [],
  "edge_cases": [],
  "expected_sensor_failures": [],
  "human_review_questions": []
}
```

Scout darf keine Grenzwerte selbst ändern und keine Entscheidung an die Safety Engine vorbei treffen.

### Llama 4 Maverick

Maverick eignet sich als zweiter Prüfer für widersprüchliche Sensordaten, ungewöhnliche Evakuierungsgraphen und die verständliche Begründung einer bereits deterministisch berechneten Empfehlung. Es soll beispielsweise prüfen:

- Sind Annahmen und Unsicherheiten vollständig?
- Widerspricht die Empfehlung einem Critical Gate?
- Sind Familienausgänge und Kapazitäten berücksichtigt?
- Ist eine menschliche Freigabe erforderlich?

Maverick sollte nicht die Rohdaten direkt in Aktuatorbefehle umwandeln.

### Empfohlene Kombination

`Scout -> Szenariogenerator -> deterministische Simulation -> Maverick als Review -> menschliche Freigabe`.

Bei Safety-Critical-Daten gilt zusätzlich:

\[
LLM\_output \not\Rightarrow actuator\_command.
\]

Das LLM-Ergebnis darf höchstens eine strukturierte Empfehlung oder einen Review-Hinweis sein.

## 11. Minimaler strukturierter Entscheidungsdatensatz

```json
{
  "timestamp": "...",
  "model_version": "...",
  "track_confidence": 0.0,
  "predicted_entry_time_s": 0.0,
  "hard_zone_intersects_family_zone": false,
  "risk_score": 0.0,
  "recommended_action": "observe|warn|request_human_review|recommend_evacuation|fail_safe",
  "candidate_routes": [],
  "critical_gate_status": "pass|fail|unknown",
  "human_approval_required": true,
  "uncertainty_summary": "..."
}
```

Ein fehlendes, widersprüchliches oder nicht validierbares Feld führt zu `unknown` und damit zu menschlicher Prüfung, nicht zu einer optimistischen Annahme.

## 12. Praktische Startwerte für den Benchmark

Als initiale, nicht automatisch als reale Betriebswerte zu verstehende Parameter können verwendet werden:

- `q_hard = 3.0` für das Unsicherheitsellipsoid;
- `minimum_observation_separation = 35 m`;
- `crowd_density_critical = 0.10` für harte Überschneidungsprüfung;
- `risk_threshold = 0.10` als konservativer Benchmarkwert;
- `human_review_if_track_confidence < 0.80`;
- `human_review_margin = 5 s` zusätzlich zu Warn- und Räumungszeit;
- `Critical-Gate-Verletzung = automatischer Fail`, unabhängig von anderen Scores.

Diese Werte müssen vor einem realen Einsatz durch eine formale Gefahrenanalyse, lokale Vorschriften, Luftfahrtfachleute und Betreiberverantwortliche ersetzt oder bestätigt werden.
