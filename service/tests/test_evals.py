"""Eval harness tests: prompt set shape, percentile math, offline fake run, report format."""
import json

import pytest

from sia_service.evals import (
    DEFAULT_PROMPTS,
    GoldFakeLLM,
    format_report,
    load_prompts,
    main,
    percentile,
    run_evals,
)


def test_prompt_set_has_at_least_30_prompts():
    prompts = load_prompts()
    assert len(prompts) >= 30
    assert len(set(prompts)) == len(prompts)


def test_prompt_set_covers_three_templates_and_out_of_domain():
    from sia_service.router import _keyword_route

    prompts = load_prompts()
    counts: dict[str, int] = {}
    for p in prompts:
        counts[_keyword_route(p)] = counts.get(_keyword_route(p), 0) + 1
    assert counts.get("stack_tower", 0) >= 8
    assert counts.get("halving_hall", 0) >= 8
    assert counts.get("room_network", 0) >= 8
    assert counts.get("out_of_domain", 0) >= 4


def test_load_prompts_skips_comments_and_blanks(tmp_path):
    p = tmp_path / "p.txt"
    p.write_text("# comment\n\nhello\n  world  \n", encoding="utf-8")
    assert load_prompts(p) == ["hello", "world"]


def test_percentile_math():
    assert percentile([], 50) == 0.0
    assert percentile([10], 50) == 10.0
    assert percentile([1, 2, 3, 4, 5], 50) == 3.0
    assert percentile([1, 2, 3, 4, 5], 0) == 1.0
    assert percentile([1, 2, 3, 4, 5], 100) == 5.0
    assert 1.0 <= percentile([1, 2, 3, 4, 5], 95) <= 5.0


def test_fake_run_is_100_percent_walkable_and_mostly_generated():
    prompts = load_prompts()
    result = run_evals(prompts, GoldFakeLLM())
    s = result["summary"]
    assert s["total"] == len(prompts)
    assert s["walkable"] == len(prompts)
    assert s["walkable_rate"] == 1.0
    assert s["counts"]["generated"] > 0
    assert s["counts"]["repaired"] == 0
    # out-of-domain prompts fall back
    assert s["by_template"]["out_of_domain"]["fallback"] == s["by_template"]["out_of_domain"]["total"]
    assert s["latency_ms"]["p50"] >= 0
    assert s["latency_ms"]["p95"] >= s["latency_ms"]["p50"]
    assert len(result["rows"]) == len(prompts)


def test_fake_run_with_no_llm_is_100_percent_fallback_and_walkable():
    result = run_evals(load_prompts()[:5], None)
    s = result["summary"]
    assert s["walkable_rate"] == 1.0
    assert s["counts"]["fallback"] == s["total"]


def test_format_report_contains_all_rates_and_latency():
    result = run_evals(load_prompts()[:3], GoldFakeLLM())
    report = format_report(result, "fake")
    for needle in ("prompts:", "walkable:", "generated:", "repaired:", "fallback:", "p50=", "p95=", "by template:"):
        assert needle in report


def test_main_writes_json_and_returns_zero(tmp_path, capsys):
    out = tmp_path / "out.json"
    code = main(["--mode", "fake", "--json", str(out)])
    assert code == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["summary"]["walkable_rate"] == 1.0
    assert "Eval report" in capsys.readouterr().out


def test_main_live_without_key_returns_2(monkeypatch, capsys):
    monkeypatch.delenv("PLANNER_API_KEY", raising=False)
    assert main(["--mode", "live"]) == 2
    assert "PLANNER_API_KEY" in capsys.readouterr().out


def test_markdown_report_is_paste_ready(capsys):
    code = main(["--mode", "fake", "--markdown"])
    assert code == 0
    out = capsys.readouterr().out
    assert "### Eval report (`fake`)" in out
    assert "| template | total | walkable | generated | repaired | fallback |" in out
    assert "p50 **" in out and "p95 **" in out
