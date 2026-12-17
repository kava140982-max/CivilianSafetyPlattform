#!/usr/bin/env python3
"""Export a bounded set of exact Mutmut survivor diffs for human triage."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess


RESULTS = Path("mutation-results.txt")
OUTPUT = Path("mutation-diffs.jsonl")
TARGET_FUNCTIONS = ("x_validate_model_bounds", "x_validate_dynamics")
MAX_MUTANTS = 25


def mutant_key(name: str) -> tuple[int, int, str]:
    function_rank = next(
        (index for index, function in enumerate(TARGET_FUNCTIONS) if function in name),
        len(TARGET_FUNCTIONS),
    )
    match = re.search(r"__mutmut_(\d+)$", name)
    return function_rank, int(match.group(1)) if match else 10**9, name


def main() -> int:
    if not RESULTS.is_file():
        OUTPUT.write_text("", encoding="utf-8")
        print("No mutation-results.txt; wrote empty diff artifact.")
        return 0

    names = re.findall(
        r"^\s*(.+): survived\s*$",
        RESULTS.read_text(encoding="utf-8"),
        flags=re.MULTILINE,
    )
    selected = sorted(
        (name for name in names if any(function in name for function in TARGET_FUNCTIONS)),
        key=mutant_key,
    )[:MAX_MUTANTS]

    rows = []
    for name in selected:
        try:
            result = subprocess.run(
                ["mutmut", "show", name],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            rows.append({
                "mutant": name,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            })
        except (OSError, subprocess.TimeoutExpired) as exc:
            rows.append({
                "mutant": name,
                "returncode": None,
                "stdout": "",
                "stderr": f"{type(exc).__name__}: {exc}",
            })

    OUTPUT.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    failures = sum(row["returncode"] != 0 for row in rows)
    print(
        f"Mutation diff export: {len(rows)} selected from {len(names)} current survivors; "
        f"{failures} diff commands returned non-zero."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
