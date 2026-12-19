#!/usr/bin/env python3
"""Deterministic offline checks for the research-benchmark release bundle.

This verifies structure and file integrity only; it does not certify model
validity, safety, regulatory compliance, or reproducibility of Julia execution.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from phase2_security import build_sbom, canonical_json  # noqa: E402

SCHEMA_FILES = {
    "civilian-assurance-module-manifest/1.0": ROOT / "schemas/civilian-assurance-module-manifest-1.0.schema.json",
    "signed-module-manifest/1.0": ROOT / "schemas/signed-module-manifest-1.0.schema.json",
    "universal-scenario/1.0": ROOT / "schemas/universal-scenario-1.0.schema.json",
    "failure-injection/1.0": ROOT / "schemas/failure-injection-1.0.schema.json",
    "verification-result/1.0": ROOT / "schemas/verification-result-1.0.schema.json",
    "evidence-bundle/1.0": ROOT / "schemas/evidence-bundle-1.0.schema.json",
    "civilian-safety-report/1.0": ROOT / "schemas/civilian-safety-report-1.0.schema.json",
    "civilian-safety-trace/1.0": ROOT / "schemas/civilian-safety-trace-1.0.schema.json",
    "civilian-safety-deviation/1.0": ROOT / "schemas/civilian-safety-deviation-1.0.schema.json",
    "civilian-safety-observation/1.0": ROOT / "schemas/civilian-safety-observation-1.0.schema.json",
    "civilian-safety-cache-manifest/1.0": ROOT / "schemas/civilian-safety-cache-manifest-1.0.schema.json",
}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def load_json(path: Path) -> Any:
    def reject_constant(value: str) -> None:
        raise ValueError(f"non-standard JSON number: {value}")

    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=reject_constant,
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_report(path: Path, config_path: Path) -> list[str]:
    report = load_json(path)
    config = load_json(config_path)
    errors: list[str] = []
    if not isinstance(report, dict):
        return ["report root must be an object"]
    required = {"schema_version", "seeds", "runs", "aggregates", "provenance"}
    missing = sorted(required - report.keys())
    if missing:
        return [f"report missing fields: {', '.join(missing)}"]
    if report["schema_version"] != "2.0":
        errors.append("unsupported report schema_version (expected 2.0)")
    if not isinstance(report["runs"], list) or not report["runs"]:
        errors.append("runs must be a non-empty array")
        return errors
    if not isinstance(report["seeds"], list) or not isinstance(report["aggregates"], dict):
        errors.append("seeds must be an array and aggregates must be an object")
        return errors
    provenance = report["provenance"]
    if not isinstance(provenance, dict):
        errors.append("provenance must be an object")
        return errors
    actual_seeds = sorted({run.get("seed") for run in report["runs"] if isinstance(run, dict)})
    if actual_seeds != report["seeds"]:
        errors.append("top-level seeds do not match seeds in run records")
    if provenance.get("seed_list") != report["seeds"]:
        errors.append("provenance seed_list does not match top-level seeds")
    if provenance.get("run_count") != len(report["runs"]):
        errors.append("provenance run_count does not match runs length")
    if provenance.get("config_sha256") != sha256(config_path):
        errors.append("provenance config_sha256 does not match the supplied config")
    if not provenance.get("julia_version") or provenance["julia_version"] == "unavailable":
        errors.append("Julia version is absent from report provenance")
    expected_run_fields = {
        "strategy", "scenario", "seed", "mission_success", "success_tier",
        "civilian_residual_risk", "observation_coverage", "coordination_stability",
        "reaction_time", "time_to_safe_state", "communication_reliability",
        "fault_tolerance", "recovery_time", "safety_blocks", "emergency_brakes",
        "messages_sent", "messages_delivered",
    }
    cell_counts: dict[str, int] = {}
    for index, run in enumerate(report["runs"]):
        if not isinstance(run, dict):
            errors.append(f"run[{index}] is not an object")
            continue
        missing_run = sorted(expected_run_fields - run.keys())
        if missing_run:
            errors.append(f"run[{index}] missing fields: {', '.join(missing_run)}")
        if run.get("success_tier") not in {"full", "degraded", "failed"}:
            errors.append(f"run[{index}] has unknown success_tier")
        for metric in ("civilian_residual_risk", "observation_coverage", "coordination_stability", "communication_reliability", "fault_tolerance"):
            value = run.get(metric)
            if not isinstance(value, (int, float)) or not 0 <= value <= 1:
                errors.append(f"run[{index}] metric {metric} is outside [0,1]")
        if isinstance(run.get("strategy"), str) and isinstance(run.get("scenario"), str):
            key = f'{run["strategy"]}/{run["scenario"]}'
            cell_counts[key] = cell_counts.get(key, 0) + 1
    if len(cell_counts) != len(report["aggregates"]):
        errors.append("aggregate cell count does not match run cells")
    aggregate_metrics = {
        "fault_tolerance", "recovery_time", "emergency_brakes", "communication_reliability",
        "messages_delivered", "reaction_time", "civilian_residual_risk", "time_to_safe_state",
        "safety_blocks", "messages_sent", "coordination_stability", "observation_coverage",
    }
    for key, count in cell_counts.items():
        aggregate = report["aggregates"].get(key)
        if not isinstance(aggregate, dict):
            errors.append(f"aggregate missing for run cell {key}")
            continue
        if aggregate.get("n") != count:
            errors.append(f"aggregate {key} n does not match run count")
        if not aggregate_metrics.issubset(aggregate):
            errors.append(f"aggregate {key} lacks one or more expected metrics")
    if not isinstance(config, dict):
        errors.append("configuration root must be an object")
    return errors


def validate_sbom(sbom_path: Path) -> list[str]:
    declared = load_json(sbom_path)
    generated = build_sbom(ROOT)
    if canonical_json(declared) != canonical_json(generated):
        return ["SBOM differs from deterministic inventory generated from the current source tree"]
    return []


def validate_manifest(
    manifest_path: Path,
    report_path: Path,
    config_path: Path,
    sbom_path: Path,
) -> list[str]:
    """Validate the checked-in manifest against the exact local artifacts."""
    manifest = load_json(manifest_path)
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["release manifest root must be an object"]
    if manifest.get("manifest_schema") != "1.0":
        errors.append("unsupported release manifest schema")
    expected = {
        "config.json": config_path,
        "report.json": report_path,
        "sbom_phase2.json": sbom_path,
    }
    files = manifest.get("files")
    if not isinstance(files, dict):
        return errors + ["release manifest files must be an object"]
    for name, path in expected.items():
        if files.get(name) != sha256(path):
            errors.append(f"release manifest hash mismatch: {name}")
    for key, path, label in (
        ("configuration", config_path, "configuration"),
        ("report", report_path, "report"),
        ("sbom", sbom_path, "SBOM"),
    ):
        expected_entry = {"path": path.name, "sha256": sha256(path)}
        if manifest.get(key) != expected_entry:
            errors.append(f"release manifest {label} entry is stale")
    source_commit = manifest.get("source_commit")
    if not isinstance(source_commit, str) or not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        errors.append("release manifest source_commit must be a 40-character Git object id")
    return errors


def validate_public_schemas() -> list[str]:
    errors: list[str] = []
    for schema_name, path in SCHEMA_FILES.items():
        if not path.is_file():
            errors.append(f"missing public JSON schema: {path.relative_to(ROOT)}")
            continue
        try:
            schema = load_json(path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"invalid public JSON schema {path.name}: {exc}")
            continue
        if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            errors.append(f"{path.name} has unsupported JSON Schema dialect")
        if schema.get("title") is None:
            errors.append(f"{path.name} is missing title")
        if schema.get("properties", {}).get("schema", {}).get("const") != schema_name:
            errors.append(f"{path.name} does not declare {schema_name}")
    return errors


def make_manifest(report_path: Path, config_path: Path, sbom_path: Path) -> dict[str, Any]:
    try:
        julia_version = subprocess.run(
            ["julia", "--version"], capture_output=True, text=True, timeout=10, check=True
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        julia_version = "NOT TESTED: Julia runtime unavailable in this environment"
    try:
        commit = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=5, check=True
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = "NOT AVAILABLE: input was supplied as an archive without Git metadata"
    files = {}
    for path in (config_path, report_path, sbom_path):
        files[path.relative_to(ROOT).as_posix()] = sha256(path)
    return {
        "manifest_schema": "1.0",
        "artifact_scope": "offline synthetic-data research benchmark bundle; integrity metadata only",
        "source_commit": commit,
        "julia_runtime": julia_version,
        "configuration": {"path": "config.json", "sha256": sha256(config_path)},
        "report": {"path": "report.json", "sha256": sha256(report_path)},
        "sbom": {"path": "sbom_phase2.json", "sha256": sha256(sbom_path)},
        "files": files,
        "limitations": [
            "file hashes establish byte identity, not truth, completeness, or safety",
            "Julia execution and report reproduction are NOT TESTED unless separately evidenced",
            "no flight, public alert, evacuation, surveillance, or operational authorization",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "report.json")
    parser.add_argument("--config", type=Path, default=ROOT / "config.json")
    parser.add_argument("--sbom", type=Path, default=ROOT / "sbom_phase2.json")
    parser.add_argument("--write-sbom", action="store_true", help="regenerate deterministic SBOM from the current source tree")
    parser.add_argument("--write-manifest", action="store_true")
    args = parser.parse_args()
    if args.write_sbom:
        generated_sbom = build_sbom(ROOT)
        args.sbom.write_text(json.dumps(generated_sbom, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    errors = validate_report(args.report, args.config) + validate_sbom(args.sbom) + validate_public_schemas()
    manifest = ROOT / "release_manifest.json"
    if args.write_manifest and not errors:
        generated = make_manifest(args.report, args.config, args.sbom)
        manifest.write_text(json.dumps(generated, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if manifest.is_file():
        errors += validate_manifest(manifest, args.report, args.config, args.sbom)
    if errors:
        print("RELEASE CHECK FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Report structure/provenance and reproducible SBOM: PASS (integrity/format checks only)")
    if args.write_manifest:
        print(f"Release manifest written: {manifest.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
