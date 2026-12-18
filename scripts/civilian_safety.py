#!/usr/bin/env python3
"""Stable local CLI for the civilian passive-observation benchmark.

This adapter intentionally wraps the existing Python benchmark without changing
its research semantics. It produces deterministic, machine-readable artifacts
and a small human-readable HTML report. It does not control hardware, issue
alerts, or interact with external services.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from safety_benchmark import run_benchmark  # noqa: E402

CLI_VERSION = "0.1.0"
REPORT_SCHEMA = "civilian-safety-report/1.0"


def _json_dump(value: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _report(metrics: dict[str, Any], *, seed: int, duration: float, source: str) -> dict[str, Any]:
    return {
        "schema": REPORT_SCHEMA,
        "cli_version": CLI_VERSION,
        "evidence": "implemented",
        "benchmark_type": "synthetic_passive_observation",
        "limitations": [
            "synthetic benchmark only",
            "no actuator commands or physical intervention logic",
            "not a certification, operational authorization, or safety guarantee",
            "Python adapter does not claim numerical Python/Julia equality",
        ],
        "run": {
            "seed": seed,
            "duration_s": duration,
            "source": source,
            "metrics": metrics,
        },
    }


def validate_report(report: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(report, dict):
        return ["report root must be an object"]
    if report.get("schema") != REPORT_SCHEMA:
        errors.append(f"schema must be {REPORT_SCHEMA}")
    if report.get("evidence") not in {"implemented", "observed", "simulated"}:
        errors.append("evidence must be an allowed evidence class")
    run = report.get("run")
    if not isinstance(run, dict):
        return errors + ["run must be an object"]
    if not isinstance(run.get("seed"), int) or isinstance(run.get("seed"), bool):
        errors.append("run.seed must be an integer")
    if not isinstance(run.get("duration_s"), (int, float)) or run.get("duration_s", 0) <= 0:
        errors.append("run.duration_s must be positive")
    metrics = run.get("metrics")
    if not isinstance(metrics, dict):
        return errors + ["run.metrics must be an object"]
    required = {
        "mission_success", "civilian_risk_score", "coordination_stability",
        "resilience_score", "time_to_safe_state", "emergency_brakes", "safety_blocks",
    }
    missing = sorted(required - metrics.keys())
    if missing:
        errors.append("metrics missing: " + ", ".join(missing))
    for key in ("civilian_risk_score", "coordination_stability", "resilience_score"):
        value = metrics.get(key)
        if not isinstance(value, (int, float)) or not 0 <= value <= 1:
            errors.append(f"metrics.{key} must be within [0,1]")
    for key in ("emergency_brakes", "safety_blocks"):
        value = metrics.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            errors.append(f"metrics.{key} must be a non-negative integer")
    return errors


def _metric_chart(metrics: dict[str, Any]) -> str:
    chart_metrics = [
        ("civilian_risk_score", float(metrics.get("civilian_risk_score", 0.0))),
        ("coordination_stability", float(metrics.get("coordination_stability", 0.0))),
        ("resilience_score", float(metrics.get("resilience_score", 0.0))),
    ]
    bars = []
    for index, (name, value) in enumerate(chart_metrics):
        width = max(0.0, min(100.0, value * 100.0))
        y = 24 + index * 34
        bars.append(
            f'<text x="0" y="{y + 13}" font-size="12">{html.escape(name)}</text>'
            f'<rect x="190" y="{y}" width="{width:.6f}" height="18" fill="#26733b"/>'
            f'<text x="300" y="{y + 13}" font-size="12">{value:.6f}</text>'
        )
    return '<svg role="img" aria-label="Benchmark metric chart" viewBox="0 0 380 130" width="100%" height="130">' + "".join(bars) + "</svg>"


def render_html(report: dict[str, Any], deviation: dict[str, Any] | None = None) -> str:
    run = report["run"]
    metrics = run["metrics"]
    rows = "\n".join(
        f"<tr><th>{html.escape(str(key))}</th><td>{html.escape(str(value))}</td></tr>"
        for key, value in metrics.items()
    )
    limitations = "".join(f"<li>{html.escape(item)}</li>" for item in report["limitations"])
    status = "PASS" if metrics.get("mission_success") else "REVIEW / NOT SUCCESSFUL"
    deviation_block = ""
    if deviation is not None:
        first = deviation.get("first_deviation")
        first_text = "none" if first is None else html.escape(json.dumps(first, sort_keys=True))
        deviation_block = f"<h2>Deviation overview</h2><p><strong>Status:</strong> {html.escape(str(deviation.get('status')))} · <strong>Count:</strong> {deviation.get('deviation_count', 0)}</p><pre>{first_text}</pre>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Civilian Safety Benchmark Report</title>
<style>body{{font:16px system-ui,sans-serif;max-width:850px;margin:2rem auto;padding:0 1rem;color:#17202a}} table{{border-collapse:collapse;width:100%;margin:1rem 0}}th,td{{border:1px solid #ccd;padding:.55rem;text-align:left}}th{{background:#eef2f5}} .status{{padding:.7rem 1rem;background:#eef6ee;border-left:4px solid #26733b}} .notice{{background:#fff8e5;padding:1rem}} pre{{white-space:pre-wrap;background:#f4f6f7;padding:1rem}}</style>
</head><body><h1>Civilian Safety Benchmark</h1>
<p class="status"><strong>Result:</strong> {html.escape(status)}</p>
<p><strong>Schema:</strong> {html.escape(report['schema'])} · <strong>CLI:</strong> {html.escape(report['cli_version'])} · <strong>Evidence:</strong> {html.escape(report['evidence'])}</p>
<p><strong>Seed:</strong> {run['seed']} · <strong>Duration:</strong> {run['duration_s']} s · <strong>Source:</strong> {html.escape(str(run['source']))}</p>
<h2>Metrics</h2><table><tbody>{rows}</tbody></table><h3>Normalized metric chart</h3>{_metric_chart(metrics)}
{deviation_block}
<div class="notice"><strong>Scope and limitations</strong><ul>{limitations}</ul></div>
</body></html>
"""


def run_command(args: argparse.Namespace) -> int:
    metrics = asdict(run_benchmark(duration=args.duration, seed=args.seed, failure_time=args.failure_time))
    report = _report(metrics, seed=args.seed, duration=args.duration, source="safety_benchmark.run_benchmark")
    errors = validate_report(report)
    if errors:
        print("Generated report is invalid: " + "; ".join(errors), file=sys.stderr)
        return 2
    _json_dump(report, args.output)
    if args.html:
        args.html.write_text(render_html(report), encoding="utf-8")
    print(f"JSON report: {args.output}")
    if args.html:
        print(f"HTML report: {args.html}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="civilian-safety", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("benchmark", help="run one deterministic Python benchmark")
    run.add_argument("--seed", type=int, default=7)
    run.add_argument("--duration", type=float, default=20.0)
    run.add_argument("--failure-time", type=float, default=8.0)
    run.add_argument("--output", type=Path, default=Path("artifacts/benchmark.json"))
    run.add_argument("--html", type=Path, default=Path("artifacts/benchmark.html"))
    run.set_defaults(handler=run_command)
    demo = sub.add_parser("demo", help="run the canonical reproducible demo")
    demo.add_argument("--output", type=Path, default=Path("artifacts/demo.json"))
    demo.add_argument("--html", type=Path, default=Path("artifacts/demo.html"))
    demo.add_argument("--seed", type=int, default=7)
    demo.add_argument("--duration", type=float, default=20.0)
    demo.add_argument("--failure-time", type=float, default=8.0)
    demo.set_defaults(handler=run_command)
    report = sub.add_parser("report", help="render an existing JSON report as HTML")
    report.add_argument("input", type=Path)
    report.add_argument("--output", type=Path, required=True)
    report.add_argument("--deviations", type=Path, help="optional D3 deviation report")
    report.set_defaults(handler=lambda args: render_command(args))
    validate = sub.add_parser("validate", help="validate a generated JSON report")
    validate.add_argument("input", type=Path)
    validate.set_defaults(handler=lambda args: validate_command(args))
    return parser


def render_command(args: argparse.Namespace) -> int:
    report = json.loads(args.input.read_text(encoding="utf-8"))
    errors = validate_report(report)
    if errors:
        print("INVALID: " + "; ".join(errors), file=sys.stderr)
        return 1
    deviation = None
    if args.deviations:
        deviation = json.loads(args.deviations.read_text(encoding="utf-8"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_html(report, deviation), encoding="utf-8")
    print(f"HTML report: {args.output}")
    return 0


def validate_command(args: argparse.Namespace) -> int:
    try:
        report = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    errors = validate_report(report)
    if errors:
        print("INVALID: " + "; ".join(errors), file=sys.stderr)
        return 1
    print(f"VALID: {args.input}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
