import ast
import copy
import json
from pathlib import Path

import pytest

from adapters import DistributedITAdapter, EnergyAdapter, RoboticsAdapter
from assurance_core import evaluate_adapter, evaluate_adapters
from module_registry import ModuleRegistry
from universal_scenario import ScenarioContractError, normalize_scenario

ROOT = Path(__file__).parent
ADAPTERS = [EnergyAdapter(), RoboticsAdapter(), DistributedITAdapter()]

def test_all_three_domains_use_same_core_contract():
    runs = evaluate_adapters(ADAPTERS, seed=17)
    assert {run.domain for run in runs} == {"energy", "robotics", "distributed-it"}
    assert all(run.contract_schema == "universal-scenario/1.0" for run in runs)
    assert all(run.agent_count > 0 and run.injection_count > 0 and run.invariant_count > 0 for run in runs)
    assert len({run.scenario_sha256 for run in runs}) == 3

def test_same_seed_reproduces_each_domain():
    for adapter in ADAPTERS:
        assert evaluate_adapter(adapter, seed=11).scenario_sha256 == evaluate_adapter(adapter, seed=11).scenario_sha256
        assert evaluate_adapter(adapter, seed=11).scenario_sha256 != evaluate_adapter(adapter, seed=12).scenario_sha256

def test_core_has_no_domain_specific_branches():
    source = (ROOT / "assurance_core.py").read_text()
    tree = ast.parse(source)
    assert 'energy' not in source and 'robotics' not in source and 'distributed-it' not in source
    assert not any(isinstance(node, ast.If) and 'domain' in ast.unparse(node.test) for node in ast.walk(tree))

def test_each_adapter_is_independently_contract_validated():
    for adapter in ADAPTERS:
        raw = adapter.build_scenario(3)
        normalized = normalize_scenario(raw)
        assert normalized["domain"] == raw["domain"]
        assert normalized["fault_model"]["injections"]

def test_cross_domain_fault_classes_are_supported_by_same_contract():
    classes = {injection["class"] for adapter in ADAPTERS for injection in adapter.build_scenario(4)["fault_model"]["injections"]}
    assert classes == {"network", "agent", "time", "data", "resource"}

def test_domain_adapter_mutation_is_rejected_by_core():
    raw = EnergyAdapter().build_scenario(1)
    raw["agents"][0]["agent_id"] = raw["agents"][1]["agent_id"]
    with pytest.raises(ScenarioContractError) as exc:
        normalize_scenario(raw)
    assert exc.value.code == "DUPLICATE_AGENT"

def test_manifests_register_without_core_domain_special_cases():
    registry = ModuleRegistry({"scenario-generation", "failure-injection"})
    for name in ("energy-reference-1.0.json", "robotics-reference-1.0.json", "distributed-it-reference-1.0.json"):
        registry.register_path(ROOT / "manifests" / name)
    assert registry.list_modules() == ("distributed-it-reference", "energy-reference", "robotics-reference")
