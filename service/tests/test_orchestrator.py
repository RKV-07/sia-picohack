"""Router, planner, repair and orchestrator tests (offline, fake providers, no API keys)."""
import copy
import json
import shutil

import pytest

from sia_service import fallback, paths
from sia_service.orchestrator import generate_scene
from sia_service.planner import SCENE_RULES, SYSTEM, build_user_prompt, plan_scene
from sia_service.providers.llm import FakeLLM, LLMError
from sia_service.repair import build_repair_prompt, repair_scene
from sia_service.router import OUT_OF_DOMAIN, W2_TEMPLATES, _keyword_route, route
from sia_service.validation import ValidationError, load_manifest, load_schema, validate

TEMPLATE_IDS = ("stack_tower", "halving_hall", "room_network")


def _route_llm(template):
    return FakeLLM([{"template": template}])


# --- router ------------------------------------------------------------------------------------

@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_router_llm_returns_template(tid):
    assert route("anything", _route_llm(tid)) == tid


def test_router_llm_out_of_domain():
    assert route("best pizza recipe", _route_llm(OUT_OF_DOMAIN)) == OUT_OF_DOMAIN


def test_router_falls_back_to_keywords_when_llm_errors():
    llm = FakeLLM([LLMError("down")])
    assert route("how does binary search work", llm) == "halving_hall"


def test_router_empty_prompt_is_out_of_domain():
    assert route("   ", _route_llm("stack_tower")) == OUT_OF_DOMAIN
    assert route(None) == OUT_OF_DOMAIN


def test_router_rejects_invalid_llm_answer_and_uses_keywords():
    llm = FakeLLM([{"template": "not_a_template"}])
    assert route("explain recursion and the call stack", llm) == "stack_tower"


@pytest.mark.parametrize(
    "prompt,expected",
    [
        ("how does recursion work", "stack_tower"),
        ("explain factorial with a call stack", "stack_tower"),
        ("how does binary search find a number", "halving_hall"),
        ("BFS visits rooms ring by ring", "room_network"),
        ("best pizza recipe", OUT_OF_DOMAIN),
        ("", OUT_OF_DOMAIN),
    ],
)
def test_keyword_route_offline(prompt, expected):
    assert _keyword_route(prompt) == expected


# --- planner -----------------------------------------------------------------------------------

def test_planner_prompt_is_grounded_in_manifest_concepts_exemplar_props(fixtures):
    user = build_user_prompt("how does recursion work", "stack_tower")
    assert "stack_tower" in user
    assert "floor_1" in user
    assert "roof" in user
    assert "Recursion and the call stack" in user
    assert "lib:brass_elevator" in user
    assert "fact(4)" in user
    assert "User prompt: how does recursion work" in user


def test_plan_scene_passes_schema_and_returns_dict(fixtures):
    llm = FakeLLM([copy.deepcopy(fixtures["stack_tower"])])
    scene = plan_scene("how does recursion work", "stack_tower", llm)
    assert scene == fixtures["stack_tower"]
    assert llm.calls[0]["schema"] == load_schema()


def test_plan_scene_raises_on_provider_failure():
    with pytest.raises(LLMError):
        plan_scene("x", "stack_tower", FakeLLM([LLMError("boom")]))


def test_plan_scene_raises_on_non_dict_response():
    with pytest.raises(LLMError):
        plan_scene("x", "stack_tower", FakeLLM(["not a dict"]))


# --- repair ------------------------------------------------------------------------------------

@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_repair_prompt_includes_template_rules(tid, manifests):
    text = build_repair_prompt("explain this", tid, {}, [])
    brief = json.loads(text.partition("Template:")[2].partition("\n\n")[0])
    for field in ("id", "anchors", "required_anchors", "tour_paths", "max_stations"):
        assert brief[field] == manifests[tid][field]


def test_planner_and_repair_share_the_scene_rules(fixtures):
    llm = FakeLLM([copy.deepcopy(fixtures["stack_tower"])])
    repair_scene("p", "stack_tower", {}, [], llm)
    for system in (SYSTEM, llm.calls[0]["system"]):
        assert SCENE_RULES in system


@pytest.mark.parametrize("tid", TEMPLATE_IDS)
def test_repair_gets_the_rules_for_errors_the_validator_did_not_list(tid, fixtures):
    """Schema errors hide template errors, so the one retry must not rely on the error list alone."""
    bad = copy.deepcopy(fixtures[tid])
    bad["stations"][0]["say"] = " ".join(["word"] * 26)
    bad["stations"][1]["anchor"] = "middle"
    llm = FakeLLM([{"template": tid}, bad, copy.deepcopy(fixtures[tid])])
    env, trace = generate_scene("explain this", llm)
    assert env["source"] == "repaired"
    assert not any("unknown_anchor" in e for e in trace.errors)  # hidden by the word-count error
    repair_call = llm.calls[2]
    assert "every anchor must be one of the template's anchors" in repair_call["system"]
    assert "say <= 25 words" in repair_call["system"]
    assert "error list can be incomplete" in repair_call["system"]
    brief = json.loads(repair_call["user"].partition("Template:\n")[2].partition("\n\n")[0])
    assert brief["id"] == tid
    assert "middle" not in brief["anchors"]


def test_repair_prompt_lists_structured_errors():
    errs = [ValidationError("say_too_many_words", "stations/0/say", "too long")]
    text = build_repair_prompt("explain recursion", "stack_tower", {"a": 1}, errs)
    assert "[say_too_many_words] stations/0/say: too long" in text
    assert '"a": 1' in text
    assert "explain recursion" in text


def test_repair_scene_passes_schema_and_returns_dict(fixtures):
    llm = FakeLLM([copy.deepcopy(fixtures["stack_tower"])])
    out = repair_scene("p", "stack_tower", {}, [], llm)
    assert out["template"] == "stack_tower"
    assert llm.calls[0]["schema"] == load_schema()


# --- orchestrator ------------------------------------------------------------------------------

def test_generated_path(fixtures):
    llm = FakeLLM([{"template": "stack_tower"}, copy.deepcopy(fixtures["stack_tower"])])
    env, trace = generate_scene("how does recursion work", llm)
    assert env["source"] == "generated"
    assert env["scene"]["template"] == "stack_tower"
    assert env["assets"] == {}
    assert env["trace_id"] == trace.trace_id
    assert trace.template == "stack_tower"
    assert trace.steps == ["route", "plan", "validate_ok"]
    assert trace.errors == []
    assert len(llm.calls) == 2


def test_repaired_path(fixtures):
    bad = copy.deepcopy(fixtures["stack_tower"])
    bad["stations"][0]["say"] = " ".join(["word"] * 26)
    good = copy.deepcopy(fixtures["stack_tower"])
    llm = FakeLLM([{"template": "stack_tower"}, bad, good])
    env, trace = generate_scene("how does recursion work", llm)
    assert env["source"] == "repaired"
    assert env["scene"] == good
    assert trace.steps == ["route", "plan", "validate_failed", "repair", "repair_ok"]
    assert any("say_too_many_words" in e for e in trace.errors)
    assert len(llm.calls) == 3


def test_repair_fails_then_fallback(fixtures):
    bad = copy.deepcopy(fixtures["stack_tower"])
    bad["stations"] = []
    llm = FakeLLM([{"template": "stack_tower"}, bad, bad])
    env, trace = generate_scene("how does recursion work", llm)
    assert env["source"] == "fallback"
    assert env["scene"]["template"] == "stack_tower"
    assert trace.steps == [
        "route", "plan", "validate_failed", "repair", "repair_failed", "fallback"
    ]
    assert len(llm.calls) == 3  # exactly one repair retry


def test_planner_error_goes_to_fallback(fixtures):
    llm = FakeLLM([{"template": "stack_tower"}, LLMError("timeout")])
    env, trace = generate_scene("how does recursion work", llm)
    assert env["source"] == "fallback"
    assert env["scene"]["template"] == "stack_tower"
    assert trace.steps == ["route", "plan", "fallback"]
    assert any("planner failed" in e for e in trace.errors)


def test_repair_error_goes_to_fallback(fixtures):
    bad = copy.deepcopy(fixtures["stack_tower"])
    bad["stations"] = []
    llm = FakeLLM([{"template": "stack_tower"}, bad, LLMError("timeout")])
    env, trace = generate_scene("how does recursion work", llm)
    assert env["source"] == "fallback"
    assert env["scene"]["template"] == "stack_tower"
    assert trace.steps == ["route", "plan", "validate_failed", "repair", "fallback"]
    assert any("repair failed" in e for e in trace.errors)


def test_out_of_domain_goes_to_fallback():
    llm = FakeLLM([{"template": OUT_OF_DOMAIN}])
    env, trace = generate_scene("best pizza recipe", llm)
    assert env["source"] == "fallback"
    assert trace.steps == ["route", "out_of_domain", "fallback"]
    assert len(llm.calls) == 1  # planner was never called


def test_no_llm_goes_to_fallback(fixtures):
    env, trace = generate_scene("how does recursion work", None)
    assert env["source"] == "fallback"
    assert env["scene"]["template"] == "stack_tower"
    assert trace.steps == ["no_llm", "fallback"]


def test_empty_prompt_goes_to_fallback(fixtures):
    env, trace = generate_scene("   ", FakeLLM([]))
    assert env["source"] == "fallback"
    assert env["scene"]["template"] == "stack_tower"
    assert trace.steps == ["empty_prompt", "fallback"]


def test_step_budget_forces_fallback(fixtures):
    llm = FakeLLM([{"template": "stack_tower"}, copy.deepcopy(fixtures["stack_tower"])])
    env, trace = generate_scene("how does recursion work", llm, max_steps=1)
    assert env["source"] == "fallback"
    assert len(llm.calls) == 1


def test_timeout_budget_forces_fallback(fixtures):
    llm = FakeLLM([{"template": "stack_tower"}, copy.deepcopy(fixtures["stack_tower"])])
    env, trace = generate_scene("how does recursion work", llm, timeout=0.0)
    assert env["source"] == "fallback"


def test_every_envelope_scene_is_valid(schema, manifests):
    llm = FakeLLM([{"template": "stack_tower"}, LLMError("x")])
    env, _ = generate_scene("how does recursion work", llm)
    assert validate(env["scene"], schema, manifests[env["scene"]["template"]]) == []


def test_planner_uses_the_routed_template(fixtures):
    llm = FakeLLM([{"template": "room_network"}, copy.deepcopy(fixtures["room_network"])])
    env, trace = generate_scene("BFS over a graph", llm)
    assert env["source"] == "generated"
    assert env["scene"]["template"] == "room_network"
    assert "room_network" in llm.calls[1]["user"]


OFFLINE_CASES = [
    ("How does BFS find the shortest path in an unweighted graph?", "room_network"),
    ("Explain graph traversal with a queue.", "room_network"),
    ("Explain level-order traversal in a tree.", "room_network"),
    ("How many comparisons does binary search need for 1000 items?", "halving_hall"),
    ("Explain recursive Fibonacci.", "stack_tower"),
]


@pytest.mark.parametrize("prompt,expected", OFFLINE_CASES)
def test_no_llm_still_returns_the_scene_for_the_topic(prompt, expected):
    env, trace = generate_scene(prompt, None)
    assert env["source"] == "fallback"
    assert env["scene"]["template"] == expected
    assert trace.template == expected


def test_no_llm_and_out_of_domain_returns_the_default_scene():
    env, trace = generate_scene("Give me a recipe for pizza.", None)
    assert env["scene"]["template"] == "stack_tower"
    assert trace.template == OUT_OF_DOMAIN


@pytest.mark.parametrize("budget,router_limit", [(2.0, 2.0), (60.0, 10.0)])
def test_every_llm_call_stays_inside_the_time_budget(budget, router_limit, fixtures):
    invalid = copy.deepcopy(fixtures["stack_tower"])
    invalid["stations"].pop()  # drops the required roof, so a repair call follows
    llm = FakeLLM([{"template": "stack_tower"}, invalid, copy.deepcopy(fixtures["stack_tower"])])
    env, _ = generate_scene("how does recursion work", llm, timeout=budget)
    assert env["source"] == "repaired"
    route_call, plan_call, repair_call = [call["timeout"] for call in llm.calls]
    assert 0 < route_call <= router_limit
    assert 0 < repair_call <= plan_call <= budget


def test_no_llm_survives_one_unreadable_manifest(tmp_path, monkeypatch):
    for folder in ("schema", "fixtures"):
        shutil.copytree(paths.repo_root() / folder, tmp_path / folder)
    (tmp_path / "schema" / "templates" / "halving_hall.manifest.json").write_text("{broken", encoding="utf-8")
    monkeypatch.setenv("SIA_REPO_ROOT", str(tmp_path))
    env, _ = generate_scene("Explain BFS on a graph.", None)
    assert env["scene"]["template"] == "room_network"
