#!/usr/bin/env python3
"""Fail CI when mutation survivors and their triage inventory disagree."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys


def main() -> int:
    triage_path = Path("MUTATION_TRIAGE_299.json")
    results_path = Path("mutation-results.txt")
    if not triage_path.is_file() or not results_path.is_file():
        print("MUTATION GATE: BLOCKED — triage inventory or current mutmut results are missing")
        return 2
    try:
        data = json.loads(triage_path.read_text(encoding="utf-8"))
        results_text = results_path.read_text(encoding="utf-8")
    except (OSError, json.JSONDecodeError) as exc:
        print(f"MUTATION GATE: BLOCKED — cannot read evidence: {exc}")
        return 2

    records = data.get("survivors")
    if not isinstance(records, list) or data.get("total") != len(records):
        print("MUTATION GATE: BLOCKED — declared triage total does not match records")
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
        print(f"MUTATION GATE: BLOCKED — {len(invalid)} malformed or unclassified triage records")
        return 2

    current = set(re.findall(r"^\\s*(.+): survived\\s*$", results_text, flags=re.MULTILINE))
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
        name for name in current & triaged.keys()
        if triaged[name]["priority"] == "HIGH"
        and triaged[name]["classification"] == "UNRESOLVED"
    )
    equivalent_without_evidence = sorted(
        name for name, item in triaged.items()
        if item["classification"] == "EQUIVALENT"
        and not item.get("verification_artifact")
        and not item.get("evidence")
    )

    print(
        f"Current mutation survivors: {len(current)}; triage records: {len(records)}; "
        f"untriaged: {len(untriaged)}; stale unresolved: {len(stale_unresolved)}; "
        f"HIGH unresolved: {len(high_open)}."
    )
    failures = False
    for label, names in (
        ("UNTRIAGED CURRENT SURVIVORS", untriaged),
        ("UNRESOLVED RECORDS ABSENT FROM CURRENT CAMPAIGN", stale_unresolved),
        ("RECORDS MARKED KILLED BUT STILL SURVIVING", killed_but_surviving),
        ("HIGH-PRIORITY UNRESOLVED SURVIVORS", high_open),
        ("EQUIVALENCE RECORDS WITHOUT EVIDENCE", equivalent_without_evidence),
    ):
        if names:
            failures = True
            print(f"{label} ({len(names)}):")
            for name in names:
                print(f"- {name}")

    if failures:
        print("MUTATION GATE: BLOCKED — reconcile every current survivor and resolve all HIGH cases.")
        return 1
    print("MUTATION GATE: PASS — current survivor set is fully reconciled and no HIGH case is unresolved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
