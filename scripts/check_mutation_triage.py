#!/usr/bin/env python3
"""Block release while current mutation survivors remain unresolved or untracked."""
from __future__ import annotations

import json
from pathlib import Path
import re
import os

TRIAGE = Path("MUTATION_TRIAGE_CURRENT.json")
RESULTS = Path("mutation-results.txt")
SURVIVOR_RE = re.compile(r"^\s*(.+): survived\s*$", re.MULTILINE)


def main() -> int:
    if not TRIAGE.is_file() or not RESULTS.is_file():
        print("MUTATION GATE: BLOCKED — current triage inventory or mutation results are missing")
        return 2
    try:
        data = json.loads(TRIAGE.read_text(encoding="utf-8"))
        results_text = RESULTS.read_text(encoding="utf-8")
    except (OSError, json.JSONDecodeError) as exc:
        print(f"MUTATION GATE: BLOCKED — cannot read evidence: {exc}")
        return 2

    records = data.get("survivors")
    if data.get("inventory_kind") != "current_mutmut_survivors":
        print("MUTATION GATE: BLOCKED — inventory is not a current Mutmut snapshot")
        return 2
    if not isinstance(records, list) or data.get("total") != len(records):
        print("MUTATION GATE: BLOCKED — declared current triage total does not match records")
        return 2
    expected_commit = os.environ.get("GITHUB_SHA")
    if expected_commit and data.get("source_commit") != expected_commit:
        print("MUTATION GATE: BLOCKED — triage inventory belongs to a different commit")
        return 2

    allowed_priorities = {"HIGH", "MEDIUM", "LOW"}
    allowed_states = {"UNRESOLVED", "KILLED", "EQUIVALENT"}
    invalid = [
        item for item in records
        if not isinstance(item, dict)
        or item.get("priority") not in allowed_priorities
        or item.get("classification") not in allowed_states
        or not isinstance(item.get("mutant"), str)
        or not item.get("mutant")
    ]
    if invalid:
        print(f"MUTATION GATE: BLOCKED — {len(invalid)} malformed or unclassified records")
        return 2

    not_checked = re.findall(r"^\\s*(.+): not checked\\s*$", results_text, flags=re.MULTILINE)
    if not_checked:
        print(f"MUTATION GATE: BLOCKED — {len(not_checked)} mutants were not checked")
        return 2
    current = set(SURVIVOR_RE.findall(results_text))
    if not current and results_text.strip():
        print("MUTATION GATE: BLOCKED — mutation result file has no parseable survivor records")
        return 2
    triaged = {item["mutant"]: item for item in records}
    untriaged = sorted(current - triaged.keys())
    stale_unresolved = sorted(
        name for name, item in triaged.items()
        if item["classification"] == "UNRESOLVED" and name not in current
    )
    killed_but_surviving = sorted(
        name for name, item in triaged.items()
        if item["classification"] == "KILLED" and name in current
    )
    high_open = sorted(
        name for name, item in triaged.items()
        if item["priority"] == "HIGH" and item["classification"] == "UNRESOLVED"
    )
    medium_open = sorted(
        name for name, item in triaged.items()
        if item["priority"] in {"MEDIUM", "LOW"} and item["classification"] == "UNRESOLVED"
    )
    equivalent_without_argument = sorted(
        name for name, item in triaged.items()
        if item["classification"] == "EQUIVALENT" and not item.get("equivalence_argument")
    )

    print(
        f"Current mutation survivors: {len(current)}; triage records: {len(records)}; "
        f"untriaged: {len(untriaged)}; stale unresolved: {len(stale_unresolved)}; "
        f"HIGH unresolved: {len(high_open)}; MEDIUM/LOW unresolved: {len(medium_open)}."
    )
    failures = False
    for label, names in (
        ("UNTRIAGED CURRENT SURVIVORS", untriaged),
        ("UNRESOLVED RECORDS ABSENT FROM CURRENT CAMPAIGN", stale_unresolved),
        ("RECORDS MARKED KILLED BUT STILL SURVIVING", killed_but_surviving),
        ("HIGH-PRIORITY UNRESOLVED SURVIVORS", high_open),
        ("MEDIUM/LOW UNRESOLVED SURVIVORS", medium_open),
        ("EQUIVALENCE RECORDS WITHOUT AN EXPLICIT ARGUMENT", equivalent_without_argument),
    ):
        if names:
            failures = True
            print(f"{label} ({len(names)}):")
            for name in names:
                print(f"- {name}")

    if failures:
        print("MUTATION GATE: BLOCKED — every current survivor needs a distinguishing test or explicit equivalence argument.")
        return 1
    print("MUTATION GATE: PASS — current survivor inventory is reconciled and every survivor is resolved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
