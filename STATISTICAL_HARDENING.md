# Statistical Hardening

Der aktuelle Runner führt 10 deterministische Seeds (1–10) für 3 Strategien und 17 Szenarien aus: 510 Runs bzw. 51 Strategie×Szenario-Zellen mit n=10. `report.json` enthält pro Zelle mean, SD, Median, IQR, Minimum, Maximum und ein deterministisches 95%-Bootstrap-Intervall mit 10.000 Resamples.

Die Schwellen bleiben: <1 % oder <0,5 SD = Rauschen; 1–5 % schwach; 5–15 % moderat; >15 % stark. Die Bootstrap-CIs sind deskriptiv und seed-/modellabhängig. Signifikanztests und gemischte Modelle sind bewusst nicht behauptet; die Implementierung nutzt keine externen Statistikpakete.

Die Seeds sind über `config.json` (`seed=1`, `runs=10`) steuerbar. Die Aggregation enthält immer ein explizites `n`. Strategieeffekte müssen gegen die Szenariovarianz gelesen werden. Kipp-Szenarien werden aus den Zellmittelwerten bestimmt; einzelne Zellunterschiede bleiben ohne breitere Seed-/Parameter-Sensitivität vorsichtig zu interpretieren.
