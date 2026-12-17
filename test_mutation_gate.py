from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

SCRIPT = Path(__file__).parent / "scripts" / "check_mutation_triage.py"
BUILD_SCRIPT = Path(__file__).parent / "scripts" / "build_current_mutation_triage.py"


def run_gate(tmp_path, records, result_lines):
    (tmp_path / "MUTATION_TRIAGE_CURRENT.json").write_text(
        json.dumps({
            "inventory_kind": "current_mutmut_survivors",
            "source_commit": os.environ.get("GITHUB_SHA", "test-sha"),
            "total": len(records),
            "survivors": records,
        }),
        encoding="utf-8",
    )
    (tmp_path / "mutation-results.txt").write_text(result_lines, encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )


def record(name, priority="HIGH", classification="UNRESOLVED", **extra):
    return {
        "mutant": name,
        "priority": priority,
        "classification": classification,
        **extra,
    }


def test_gate_blocks_high_unresolved_and_reports_exact_current_mutant(tmp_path):
    name = "production_pipeline.x_validate_model_bounds__mutmut_1"
    result = run_gate(tmp_path, [record(name)], f"    {name}: survived\n")
    assert result.returncode == 1
    assert "HIGH-PRIORITY UNRESOLVED SURVIVORS (1)" in result.stdout
    assert name in result.stdout


def test_gate_blocks_untriaged_and_stale_unresolved_survivors(tmp_path):
    stale = "module.fn__mutmut_1"
    current = "module.fn__mutmut_2"
    result = run_gate(
        tmp_path,
        [record(stale, priority="MEDIUM")],
        f"{current}: survived\n",
    )
    assert result.returncode == 1
    assert "UNTRIAGED CURRENT SURVIVORS (1)" in result.stdout
    assert "UNRESOLVED RECORDS ABSENT FROM CURRENT CAMPAIGN (1)" in result.stdout


def test_gate_passes_only_when_current_inventory_is_reconciled(tmp_path):
    current = "module.fn__mutmut_2"
    killed = "module.fn__mutmut_1"
    records = [
        record(current, priority="MEDIUM", classification="EQUIVALENT",
               equivalence_argument="The changed branch is unreachable under the validated input contract."),
        record(killed, priority="HIGH", classification="KILLED",
               evidence="Exact current run reports killed."),
    ]
    result = run_gate(tmp_path, records, f"{current}: survived\n")
    assert result.returncode == 0
    assert "MUTATION GATE: PASS" in result.stdout


def test_gate_requires_explicit_equivalence_argument(tmp_path):
    current = "module.fn__mutmut_2"
    result = run_gate(
        tmp_path,
        [record(current, priority="MEDIUM", classification="EQUIVALENT",
                evidence="Looks equivalent.")],
        f"{current}: survived\n",
    )
    assert result.returncode == 1
    assert "EQUIVALENCE RECORDS WITHOUT AN EXPLICIT ARGUMENT (1)" in result.stdout


def test_gate_rejects_missing_or_unparseable_current_results(tmp_path):
    missing = subprocess.run(
        [sys.executable, str(SCRIPT)], cwd=tmp_path, capture_output=True, text=True
    )
    assert missing.returncode == 2

    (tmp_path / "MUTATION_TRIAGE_CURRENT.json").write_text(
        json.dumps({
            "inventory_kind": "current_mutmut_survivors",
            "source_commit": os.environ.get("GITHUB_SHA", "test-sha"),
            "total": 0,
            "survivors": [],
        }),
        encoding="utf-8",
    )
    (tmp_path / "mutation-results.txt").write_text("no survivor records", encoding="utf-8")
    malformed = subprocess.run(
        [sys.executable, str(SCRIPT)], cwd=tmp_path, capture_output=True, text=True
    )
    assert malformed.returncode == 2


def test_gate_rejects_any_mutant_not_checked(tmp_path):
    result = run_gate(tmp_path, [], "module.fn__mutmut_3: not checked\\n")
    assert result.returncode == 2
    assert "1 mutants were not checked" in result.stdout


def test_current_inventory_builder_is_commit_bound_and_prioritizes_safety_paths(tmp_path):
    names = [
        "production_pipeline.x_run_pipeline__mutmut_1: survived",
        "realtime_reachability.x_batch_reachability__mutmut_2: survived",
        "realtime_reachability.x_broad_phase_grid__mutmut_3: survived",
        "new_module.x_new_safety_function__mutmut_4: survived",
    ]
    (tmp_path / "mutation-results.txt").write_text("\\n".join(names) + "\\n", encoding="utf-8")
    env = os.environ.copy()
    env["GITHUB_SHA"] = "test-commit"
    result = subprocess.run(
        [sys.executable, str(BUILD_SCRIPT)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    data = json.loads((tmp_path / "MUTATION_TRIAGE_CURRENT.json").read_text(encoding="utf-8"))
    assert data["source_commit"] == "test-commit"
    assert data["total"] == 4
    assert data["priority_counts"] == {"HIGH": 3, "MEDIUM": 1}
