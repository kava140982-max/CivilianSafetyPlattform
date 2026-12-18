#!/usr/bin/env python3
"""Run a fail-closed Python/Julia trace parity matrix.

This is a local/CI diagnostic gate for the explicitly selected scenarios and
seeds. It compares normalized trace fields, not the engine identity field.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.deviation_classification import compare_traces  # noqa: E402
from scripts.trace_contract import validate_trace  # noqa: E402

SCHEMA = "civilian-safety-parity/1.0"
DEFAULT_SCENARIOS = (
    ROOT / "examples/canonical_trace_scenario.json",
    ROOT / "artifacts/d2d3/minimized_scenario.json",
)
DEFAULT_SEEDS = (1, 2, 3)


def _run(command: Sequence[str]) -> None:
    result = subprocess.run(command, cwd=ROOT, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip() or "no subprocess output"
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(command)}\n{detail}")


def _trace_pair(scenario: Path, seed: int, julia: str, work: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    input_data = json.loads(scenario.read_text(encoding="utf-8"))
    input_data["seed"] = seed
    scenario_input = work / f"{scenario.stem}-seed-{seed}.json"
    python_output = work / f"python-{scenario.stem}-seed-{seed}.json"
    julia_output = work / f"julia-{scenario.stem}-seed-{seed}.json"
    scenario_input.write_text(json.dumps(input_data, sort_keys=True) + "\n", encoding="utf-8")
    _run([sys.executable, "scripts/python_trace.py", str(scenario_input), "--output", str(python_output)])
    _run([julia, "--startup-file=no", "--project=.", "scripts/julia_trace.jl", str(scenario_input), str(julia_output)])
    python_trace = json.loads(python_output.read_text(encoding="utf-8"))
    julia_trace = json.loads(julia_output.read_text(encoding="utf-8"))
    for engine, trace in (("python", python_trace), ("julia", julia_trace)):
        errors = validate_trace(trace)
        if errors:
            raise ValueError(f"{engine} trace invalid for {scenario.name} seed {seed}: {'; '.join(errors)}")
    return python_trace, julia_trace


def run_matrix(scenarios: list[Path], seeds: list[int], julia: str) -> dict[str, Any]:
    cases: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="civilian-safety-parity-") as temporary:
        work = Path(temporary)
        for scenario in scenarios:
            for seed in seeds:
                python_trace, julia_trace = _trace_pair(scenario, seed, julia, work)
                comparison = compare_traces(python_trace, julia_trace)
                cases.append({
                    "scenario": scenario.relative_to(ROOT).as_posix(),
                    "seed": seed,
                    "status": comparison["status"],
                    "deviation_count": comparison["deviation_count"],
                    "first_deviation": comparison["first_deviation"],
                })
    deviations = [case for case in cases if case["deviation_count"]]
    return {
        "schema": SCHEMA,
        "status": "PASS_WITHIN_TOLERANCE" if not deviations else "DEVIATION_RECORDED",
        "parity_claim": "field_equivalence_for_selected_scenarios_and_seeds" if not deviations else "none",
        "scenario_count": len(scenarios),
        "seed_count": len(seeds),
        "comparison_count": len(cases),
        "deviation_count": len(deviations),
        "cases": cases,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--julia", default="julia")
    parser.add_argument("--scenarios", nargs="*", type=Path, default=list(DEFAULT_SCENARIOS))
    parser.add_argument("--seeds", nargs="*", type=int, default=list(DEFAULT_SEEDS))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    scenarios = [path if path.is_absolute() else ROOT / path for path in args.scenarios]
    missing = [str(path) for path in scenarios if not path.is_file()]
    if missing:
        raise SystemExit("missing scenarios: " + ", ".join(missing))
    result = run_matrix(scenarios, args.seeds, args.julia)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("status", "comparison_count", "deviation_count")}, sort_keys=True))
    return 0 if result["deviation_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
