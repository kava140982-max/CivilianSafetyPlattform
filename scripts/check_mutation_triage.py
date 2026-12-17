#!/usr/bin/env python3
"""Fail CI while high-priority mutation survivors remain unresolved."""
from __future__ import annotations

import json
from pathlib import Path
import sys


def main() -> int:
    path = Path("MUTATION_TRIAGE_299.json")
    if not path.is_file():
        print("MUTATION GATE: BLOCKED — triage inventory is missing")
        return 2
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"MUTATION GATE: BLOCKED — cannot read triage inventory: {exc}")
        return 2

    survivors = data.get("survivors")
    if not isinstance(survivors, list) or data.get("total") != len(survivors):
        print("MUTATION GATE: BLOCKED — declared total does not match survivor records")
        return 2

    allowed_priorities = {"HIGH", "MEDIUM", "LOW"}
    allowed_states = {"UNRESOLVED", "KILLED", "EQUIVALENT"}
    invalid = [
        item for item in survivors
        if not isinstance(item, dict)
        or item.get("priority") not in allowed_priorities
        or item.get("classification") not in allowed_states
    ]
    if invalid:
        print(f"MUTATION GATE: BLOCKED — {len(invalid)} malformed or unclassified records")
        return 2

    high_open = [
        item for item in survivors
        if item["priority"] == "HIGH" and item["classification"] == "UNRESOLVED"
    ]
    unresolved = [item for item in survivors if item["classification"] == "UNRESOLVED"]
    print(
        f"Mutation triage: {len(survivors)} records; "
        f"{len(unresolved)} unresolved overall; {len(high_open)} HIGH unresolved."
    )
    if high_open:
        print("MUTATION GATE: BLOCKED — every HIGH survivor needs a distinguishing regression test or documented equivalence evidence.")
        for item in high_open:
            print(f"- {item.get('mutant', '<unknown mutant>')}")
        return 1

    print("MUTATION GATE: PASS — no unresolved HIGH-priority survivor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
