# Decisions

## D1: Standardbibliotheks-only
Keine externen Pakete: reproduzierbarer lokaler Betrieb und keine Netzwerkabhängigkeit. Bootstrap, JSON-Export und Hashing sind deshalb selbst bzw. mit Julia-Standardbibliotheken implementiert.

## D2: Deterministische Seeds
`seed` plus `runs` steuern die Replikation. Identische Eingaben erzeugen identische Runs; die Seed-Liste wird im Report gespeichert.

## D3: Fail-closed Safety
Konsensschätzungen dürfen nur passive Beobachtungsziele beeinflussen. Safety-Gates blockieren riskante Ziele und lösen keine Kontrolle des beobachteten Objekts aus.

## D4: Success-Tiers statt boolescher Pauschalerfolg
Risiko, Stabilität und Safety-Blocks werden gemeinsam bewertet. Die Schwellen sind explizit dokumentiert und keine Realweltgrenzen.
