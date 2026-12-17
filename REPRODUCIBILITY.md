# Reproducibility

Voraussetzung: Julia 1.9 oder neuer; das im gelieferten `report.json` gespeicherte Laufzeitfeld nennt Julia 1.10.10. Es werden keine externen Julia-Pakete benötigt.

```bash
make reproduce
make test
make fuzz
python scripts/release_checks.py
```

`make reproduce` erzeugt `report.json` aus `config.json`. Schema 2.0 enthält Einzelläufe, Seeds, Aggregate und einen Provenienzblock. Die Release-Prüfung kontrolliert Schemafelder, interne Seed-/Run-Konsistenz, Konfigurationshash und SBOM-Reproduzierbarkeit.

Der CI-Workflow führt Test und Fuzzing aus und erzeugt den Benchmarkreport zweimal. `cmp` prüft, ob beide Läufe bytegleich sind. Das ist ein Wiederholbarkeitscheck im CI-Lauf, aber kein Vergleich mit einem eingefrorenen Golden-Report. Eine vom Archiv unabhängige Git-Commit-Historie liegt dieser Übergabe nicht bei.

Das Archiv enthält keine `.git`-Metadaten. Julia ist in der aktuellen Ausführungsumgebung nicht installiert. Deshalb sind Julia-Test, Fuzzing, Reproduktion, Arbeitsverzeichniswechsel und Laufzeitverhalten hier `NOT TESTED`. Der Report aus dem Archiv nennt Julia 1.10.10 und `git_commit: unavailable`; diese gespeicherten Felder wurden nicht durch eine neue Julia-Ausführung bestätigt.

Identische Julia-Version, Konfiguration, Code und Seeds sollen identische Ergebnisse liefern. Eine CI-Wiederholung ist dafür ein technischer Nachweis im geprüften Lauf, aber keine Aussage über Hardwareunterschiede, statistische Gültigkeit oder reale Einsatzbedingungen. Die Szenario-Proxys und ihre Grenzen sind in `SCENARIO_SEMANTICS.md` festgehalten.
