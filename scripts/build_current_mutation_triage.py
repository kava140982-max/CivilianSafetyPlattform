#!/usr/bin/env python3
"""Build a commit-bound triage inventory from the current Mutmut survivor export."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys
from collections import Counter

RESULTS = Path("mutation-results.txt")
OUTPUT = Path("MUTATION_TRIAGE_CURRENT.json")
SURVIVOR_RE = re.compile(r"^\s*(.+): survived\s*$", re.MULTILINE)

HIGH_FUNCTIONS = (
    "x_run_pipeline",
    "x_batch_reachability",
    "x_validate_model_bounds",
    "x_validate_dynamics",
)
MEDIUM_FUNCTIONS = (
    "x_broad_phase_grid",
    "x_broad_phase_pairs",
    "x_demo_inputs",
    "x__square_outer_polygon",
    "xǁSafetyDecisionǁto_json",
)


def priority_for(mutant: str) -> tuple[str, str]:
    if any(name in mutant for name in HIGH_FUNCTIONS):
        return "HIGH", "safety-critical pipeline, model bounds, dynamics, or reachability path"
    if any(name in mutant for name in MEDIUM_FUNCTIONS):
        return "MEDIUM", "supporting geometry, demo-input, or serialization path"
    return "HIGH", "unknown function conservatively treated as high risk"


def main() -> int:
    if not RESULTS.is_file():
        print("CURRENT TRIAGE: BLOCKED — mutation-results.txt is missing")
        return 2
    raw = RESULTS.read_text(encoding="utf-8")
    names = sorted(set(SURVIVOR_RE.findall(raw)))
    not_checked = re.findall(r"^\s*(.+): not checked\s*$", raw, flags=re.MULTILINE)
    if not_checked:
        print(f"CURRENT TRIAGE: BLOCKED — {len(not_checked)} mutants were not checked")
        return 2
    if not names and raw.strip():
        print("CURRENT TRIAGE: BLOCKED — no parseable survivor records")
        return 2

    records = []
    counts: Counter[str] = Counter()
    for name in names:
        priority, rationale = priority_for(name)
        counts[priority] += 1
        records.append({
            "mutant": name,
            "priority": priority,
            "classification": "UNRESOLVED",
            "priority_rationale": rationale,
            "evidence": None,
            "equivalence_argument": None,
        })

    data = {
        "schema_version": 1,
        "inventory_kind": "current_mutmut_survivors",
        "source_commit": os.environ.get("GITHUB_SHA", "unknown"),
        "source_run_id": os.environ.get("GITHUB_RUN_ID", "unknown"),
        "total": len(records),
        "priority_counts": dict(sorted(counts.items())),
        "survivors": records,
    }
    OUTPUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"CURRENT TRIAGE: {len(records)} current survivors; "
        f"HIGH={counts['HIGH']}; MEDIUM={counts['MEDIUM']}; "
        f"source_commit={data['source_commit']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
