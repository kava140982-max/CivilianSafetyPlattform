from __future__ import annotations

import json
from pathlib import Path

from scripts.civilian_safety import REPORT_SCHEMA, main, validate_report


def test_demo_is_deterministic_and_valid(tmp_path: Path) -> None:
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    assert main(["demo", "--output", str(first), "--html", str(tmp_path / "first.html")]) == 0
    assert main(["demo", "--output", str(second), "--html", str(tmp_path / "second.html")]) == 0
    first_report = json.loads(first.read_text(encoding="utf-8"))
    second_report = json.loads(second.read_text(encoding="utf-8"))
    assert first_report == second_report
    assert first_report["schema"] == REPORT_SCHEMA
    assert validate_report(first_report) == []


def test_validate_rejects_missing_metric(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps({"schema": REPORT_SCHEMA}), encoding="utf-8")
    assert main(["validate", str(path)]) == 1


def test_report_command_writes_html(tmp_path: Path) -> None:
    source = tmp_path / "report.json"
    output = tmp_path / "report.html"
    assert main(["benchmark", "--output", str(source), "--html", str(tmp_path / "initial.html")]) == 0
    assert main(["report", str(source), "--output", str(output)]) == 0
    html = output.read_text(encoding="utf-8")
    assert "Civilian Safety Benchmark" in html
    assert "Normalized metric chart" in html
    deviations = tmp_path / "deviations.json"
    deviations.write_text(json.dumps({"status": "DEVIATION_RECORDED", "deviation_count": 1, "first_deviation": {"step": 2, "field": "risk_values.aggregate_risk"}}), encoding="utf-8")
    assert main(["report", str(source), "--output", str(output), "--deviations", str(deviations)]) == 0
    assert "Deviation overview" in output.read_text(encoding="utf-8")
