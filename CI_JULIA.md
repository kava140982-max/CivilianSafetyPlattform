# Julia in der CI/CD-Pipeline

Die Julia-Prüfungen laufen in GitHub Actions als eigener Job `julia-research-validation`. Der Job ist vom Python-Job getrennt, damit ein Python-Fehler nicht durch eine fehlende oder fehlerhafte Julia-Runtime verdeckt wird.

## Ablauf im Repository

1. `actions/checkout` lädt den eingefrorenen Commit.
2. `julia-actions/setup-julia` installiert Julia 1.10.
3. `julia-actions/cache` cached die Julia-Umgebung.
4. `julia --startup-file=no --project=. -e 'using Pkg; Pkg.instantiate()'` installiert die deklarierte `Project.toml`-Umgebung.
5. `test/runtests.jl` führt die Julia-Regressions- und Integrationstests aus.
6. `test/julia_trace_tests.jl` prüft Trace-Adapter, Schema und deterministische Wiederholung.
7. `test/fuzz.jl` führt die deterministischen Julia-Fuzzfälle aus.
8. `scripts/reproduce.jl` wird zweimal ausgeführt. `cmp` bricht den Job ab, wenn die Reports nicht bytegleich sind.
9. Python-Validatoren prüfen Julia-Traces, Cross-Engine-Abweichungen, Replay-Verträge, Report und SBOM.
10. Logs und JSON-Diagnosen werden auch bei Fehlern als GitHub-Artefakte hochgeladen.

Die Workflow-Datei pinnt die Actions auf vollständige Commit-SHAs. Das verhindert, dass eine bewegliche Action-Tag-Referenz unbemerkt eine andere Action-Version ausführt.

## Lokale Entsprechung

Mit installierter Julia-Version 1.9 oder neuer können die zentralen Schritte lokal ausgeführt werden:

```bash
julia --startup-file=no --project=. -e 'using Pkg; Pkg.instantiate()'
julia --startup-file=no --project=. test/runtests.jl
julia --startup-file=no --project=. test/julia_trace_tests.jl
julia --startup-file=no --project=. test/fuzz.jl
julia --startup-file=no --project=. scripts/reproduce.jl
cp report.json report-first.json
julia --startup-file=no --project=. scripts/reproduce.jl
cmp --silent report-first.json report.json
```

Alternativ kapseln die Makefile-Ziele die Runtime-Prüfung:

```bash
make test
make fuzz
make reproduce
```

## Typische Fehlerdiagnose

- `Package ... not found`: `Pkg.instantiate()` im Repository-Root ausführen und prüfen, ob `Project.toml` und `Manifest.toml` gemeinsam verwendet werden.
- Unterschiedliche Reports bei `cmp`: Julia-Version, Seed, Konfiguration oder Quellstand unterscheiden sich. Beide Reports und `julia --version` als Artefakt sichern.
- Trace-Validatorfehler: zuerst `julia-trace.json`, danach `python scripts/trace_contract.py` beziehungsweise den im Workflow verwendeten Validator prüfen.
- Cross-Engine-Abweichungen: `julia-python-deviation.json` und `cross-engine-parity.json` bewerten. Eine aufgezeichnete Abweichung ist kein Paritätsnachweis.
- Fehlende Julia-Ausführung: Der Release-Gate-Status bleibt `NOT TESTED`; ein Python-only-Erfolg darf den Julia-Gate nicht ersetzen.

## Schutz gegen falsche Freigaben

Der Job behandelt Testfehler, nichtdeterministische Doppelreplays, ungültige Traces und fehlerhafte Report-/SBOM-Provenienz als CI-Fehler. Die Artefaktablage mit `if: always()` dient der Diagnose und macht einen fehlgeschlagenen Job nicht erfolgreich.
