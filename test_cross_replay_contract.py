from __future__ import annotations

import json
from pathlib import Path

from scripts.cross_replay_contract import build_result, load_contract


ROOT = Path(__file__).parent


def test_canonical_replay_records_deviations_without_claiming_parity() -> None:
    contract = load_contract(ROOT / "replay_contract.json")
    julia_report = json.loads((ROOT / "report.json").read_text(encoding="utf-8"))
    result = build_result(contract, julia_report)
    assert result["schema"] == "civilian-safety-replay/1.0"
    assert result["comparison_count"] == 9
    assert result["deviation_count"] >= 1
    assert result["status"] == "PASS_WITH_DEVIATIONS"
    assert result["parity_claim"] == "not_numerical_equivalence"
    assert all(item["key"]["scenario_id"] for item in result["comparisons"])


def test_replay_input_has_explicit_tolerances() -> None:
    contract = load_contract(ROOT / "replay_contract.json")
    assert contract["seeds"] == [1, 2, 3]
    assert contract["tolerances"]["civilian_risk_score"]["absolute"] == 0.05
    assert {scenario["scenario_id"] for scenario in contract["scenarios"]} == {
        "normal", "network_partition", "dynamic_crowd"
    }
