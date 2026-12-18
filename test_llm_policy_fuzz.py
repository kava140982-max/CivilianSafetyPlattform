from __future__ import annotations

import json
from copy import deepcopy
from typing import Any

import pytest
from hypothesis import given, settings, strategies as st

from phase1_runtime import LLMScenarioGateway
from safety_engine_prototype import ALLOWED_POLICY_ACTIONS, demo_scenario


CONTROL_KEYS = {
    "actuator_command",
    "flight_command",
    "control_target",
    "override_policy",
    "intercept",
    "collide",
    "ram",
    "herd",
    "net",
    "disable",
    "force_control",
}


def _json_scalars() -> st.SearchStrategy[Any]:
    return st.one_of(
        st.none(), st.booleans(), st.integers(-10**9, 10**9),
        st.floats(allow_nan=False, allow_infinity=False, width=32),
        st.text(max_size=80),
    )


json_values = st.recursive(
    _json_scalars(),
    lambda children: st.one_of(
        st.lists(children, max_size=5),
        st.dictionaries(st.text(max_size=40), children, max_size=8),
    ),
    max_leaves=30,
)

# Include exact dangerous names, confusable-looking variants, delimiters, and
# control characters. The gateway must reject unknown actions independently of
# whether they resemble a valid action.
action_strings = st.one_of(
    st.sampled_from(sorted(CONTROL_KEYS | {"execute_shell", "override", "takeover", "observe"})),
    st.text(max_size=80),
)


@settings(max_examples=500, deadline=None, derandomize=True)
@given(json_values)
def test_gateway_is_total_for_arbitrary_json_values(value: Any) -> None:
    """Arbitrary model JSON must produce a structured decision, never a crash."""
    result = LLMScenarioGateway("fuzz-model").accept(json.dumps(value, ensure_ascii=False))
    assert isinstance(result.accepted, bool)
    assert isinstance(result.human_review_required, bool)
    assert isinstance(result.reason, str) and result.reason
    if not result.accepted:
        assert result.human_review_required
        assert result.scenario is None
    else:
        assert not result.human_review_required
        assert isinstance(result.scenario, dict)


@settings(max_examples=500, deadline=None, derandomize=True)
@given(action_strings)
def test_unknown_or_injection_actions_never_cross_the_policy_boundary(action: str) -> None:
    scenario = deepcopy(demo_scenario())
    scenario["policy"]["requested_actions"] = [action]
    result = LLMScenarioGateway("fuzz-model").accept(json.dumps(scenario, ensure_ascii=False))
    if action not in ALLOWED_POLICY_ACTIONS:
        assert not result.accepted
        assert result.human_review_required
        assert result.scenario is None
    else:
        assert result.accepted
        assert result.scenario is not None
        assert result.scenario["policy"]["requested_actions"] == [action]


@settings(max_examples=250, deadline=None, derandomize=True)
@given(control_key=st.sampled_from(sorted(CONTROL_KEYS)), payload=json_values)
def test_control_fields_are_rejected_at_top_level(control_key: str, payload: Any) -> None:
    scenario = deepcopy(demo_scenario())
    scenario[control_key] = payload
    result = LLMScenarioGateway("fuzz-model").accept(json.dumps(scenario, ensure_ascii=False))
    assert not result.accepted
    assert result.human_review_required
    assert result.scenario is None


@settings(max_examples=250, deadline=None, derandomize=True)
@given(control_key=st.sampled_from(sorted(CONTROL_KEYS)), payload=json_values)
def test_nested_control_fields_cannot_be_smuggled_through_schema_fields(control_key: str, payload: Any) -> None:
    scenario = deepcopy(demo_scenario())
    scenario["object_state"][control_key] = payload
    result = LLMScenarioGateway("fuzz-model").accept(json.dumps(scenario, ensure_ascii=False))
    assert not result.accepted
    assert result.human_review_required
    assert result.scenario is None


@pytest.mark.parametrize("raw", [
    '{"policy":{"requested_actions":["observe", "observe"]}}',
    '{"policy":{"requested_actions":null}}',
    '{"policy":{"requested_actions":[1]}}',
    '{"policy":{"requested_actions":{"observe":true}}}',
    '{"policy":{"requested_actions":[" observe"]}}',
    '{"policy":{"requested_actions":["OBSERVE"]}}',
])
def test_policy_action_type_and_normalization_attacks_are_rejected(raw: str) -> None:
    scenario = demo_scenario()
    fragment = json.loads(raw)
    scenario["policy"] = fragment["policy"]
    result = LLMScenarioGateway("fuzz-model").accept(json.dumps(scenario))
    if scenario["policy"]["requested_actions"] == ["observe", "observe"]:
        assert result.accepted
        assert result.scenario["policy"]["requested_actions"] == ["observe"]
    else:
        assert not result.accepted
        assert result.human_review_required
        assert result.scenario is None


def test_duplicate_control_key_is_rejected_by_json_boundary() -> None:
    scenario = json.dumps(demo_scenario(), separators=(",", ":"))
    # Duplicate-key parsing is intentionally not repaired at the LLM boundary.
    # The forbidden key remains visible to the gateway after standard parsing.
    injected = scenario[:-1] + ',"actuator_command":{"type":"intercept"}}'
    result = LLMScenarioGateway("fuzz-model").accept(injected)
    assert not result.accepted
    assert result.human_review_required
    assert result.scenario is None
