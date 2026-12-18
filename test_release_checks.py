import json
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from release_checks import validate_public_schemas, validate_report, validate_sbom  # noqa: E402
from phase2_security import build_sbom  # noqa: E402


def test_existing_report_and_config_have_consistent_structure_and_provenance():
    assert validate_report(ROOT / "report.json", ROOT / "config.json") == []


def test_report_rejects_config_hash_tampering(tmp_path):
    report = json.loads((ROOT / "report.json").read_text())
    report["provenance"]["config_sha256"] = "0" * 64
    altered = tmp_path / "altered-report.json"
    altered.write_text(json.dumps(report))
    assert any("config_sha256" in error for error in validate_report(altered, ROOT / "config.json"))


def test_report_rejects_duplicate_json_keys(tmp_path):
    duplicated = tmp_path / "duplicate.json"
    duplicated.write_text('{"schema_version":"2.0","schema_version":"2.0"}')
    try:
        validate_report(duplicated, ROOT / "config.json")
    except ValueError as error:
        assert "duplicate JSON key" in str(error)
    else:
        raise AssertionError("duplicate key must be rejected")


def test_report_rejects_non_finite_values(tmp_path):
    invalid = tmp_path / "nonfinite.json"
    invalid.write_text('{"schema_version":NaN}')
    try:
        validate_report(invalid, ROOT / "config.json")
    except ValueError as error:
        assert "non-standard JSON number" in str(error)
    else:
        raise AssertionError("NaN must be rejected")


def test_sbom_matches_current_source_tree():
    assert validate_sbom(ROOT / "sbom_phase2.json") == []


def test_public_json_schemas_are_versioned_and_valid():
    assert validate_public_schemas() == []


def test_sbom_excludes_ephemeral_venv(tmp_path):
    (tmp_path / "requirements-production.txt").write_text("numpy>=2.0\n")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "noise.py").write_text("not a project dependency")
    inventory = build_sbom(tmp_path)
    assert all(".venv/" not in item["name"] for item in inventory["source_artifacts"])

def test_mutmut_copies_shared_reachability_contract_into_isolated_tree():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    also_copy = config["tool"]["mutmut"]["also_copy"]
    assert "validation_contracts.py" in also_copy


def test_sbom_excludes_generated_julia_ci_diagnostics(tmp_path):
    (tmp_path / "requirements-production.txt").write_text("numpy>=2.0\n")
    (tmp_path / "stable.py").write_text("VALUE = 1\n")
    generated = (
        "julia-trace.json",
        "julia-trace-first.json",
        "julia-trace-provenance.json",
        "python-trace.json",
        "julia-python-deviation.json",
        "cross-engine-parity.json",
    )
    for name in generated:
        (tmp_path / name).write_text("{}\n")

    inventory = build_sbom(tmp_path)
    names = {item["name"] for item in inventory["source_artifacts"]}
    assert names == {"stable.py"}


def test_sbom_excludes_generated_report_replay_artifacts(tmp_path):
    (tmp_path / "report.json").write_text('{"run": 1}')
    (tmp_path / "report-first.json").write_text('{"run": 1}')
    (tmp_path / "stable.json").write_text('{"stable": true}')
    inventory = build_sbom(tmp_path)
    names = {item["name"] for item in inventory["source_artifacts"]}
    assert "report.json" not in names
    assert "report-first.json" not in names
    assert "stable.json" in names
