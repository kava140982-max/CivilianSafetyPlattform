JULIA ?= $(shell command -v julia 2>/dev/null || true)
PYTHON ?= python3

.PHONY: test fuzz bench broad-phase-bench cross-replay reproduce audit lint coverage python-core-test python-core-coverage python-core-mutation cli-demo cli-test

test:
		@test -n "$(JULIA)" || (echo "Julia 1.9+ erforderlich; bitte JULIA setzen oder Julia installieren."; exit 127)
		$(JULIA) --startup-file=no --project=. test/runtests.jl

fuzz:
		@test -n "$(JULIA)" || (echo "Julia 1.9+ erforderlich; bitte JULIA setzen oder Julia installieren."; exit 127)
		$(JULIA) --startup-file=no --project=. test/fuzz.jl

bench:
		@test -n "$(JULIA)" || (echo "Julia 1.9+ erforderlich; bitte JULIA setzen oder Julia installieren."; exit 127)
		$(JULIA) --startup-file=no --project=. benchmark_runner.jl config.json report.json

broad-phase-bench:
		$(PYTHON) scripts/benchmark_broad_phase_grid.py --baseline benchmarks/broad_phase_grid_baseline.json --output broad_phase_grid_benchmark.json

cross-replay:
		@test -n "$(JULIA)" || (echo "Julia 1.9+ erforderlich; bitte JULIA setzen oder Julia installieren."; exit 127)
		$(JULIA) --startup-file=no --project=. scripts/reproduce.jl
		$(PYTHON) scripts/cross_replay_contract.py --julia-report report.json --output cross_replay.json

reproduce:
		@test -n "$(JULIA)" || (echo "Julia 1.9+ erforderlich; bitte JULIA setzen oder Julia installieren."; exit 127)
		$(JULIA) --startup-file=no --project=. scripts/reproduce.jl

audit:
	@echo "Auditquelle: ADVERSARIAL_AUDIT.md; Report mit make reproduce neu erzeugen."

lint:
	@echo "Julia-Standardbibliotheken verwendet; manuelle Lint-Prüfung erforderlich."

coverage:
	@echo "Coverage-Ziel dokumentiert in TEST_HARDENING.md; Julia Coverage.jl ist optional."

python-core-test:
	$(PYTHON) -m pytest -q test_python_core_adversarial.py test_production_pipeline.py test_phase1_safety_properties.py

python-core-coverage:
	coverage run --branch -m pytest -q test_python_core_adversarial.py test_production_pipeline.py test_phase1_safety_properties.py
	coverage report -m

python-core-mutation:
		mutmut run

cli-demo:
		$(PYTHON) scripts/civilian_safety.py demo

cli-test:
		$(PYTHON) -m pytest -q test_cli.py
