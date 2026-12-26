"""Eval harness: run the prompt set through the orchestrator and report rates + latency.

See docs/architecture/validator.md ("Soak test"). Two modes:

- ``fake``: offline, deterministic. A gold fake LLM routes with the keyword router and fills each
  routed template with its gold fixture. Use it in CI to prove the pipeline never crashes and every
  prompt ends in a valid scene.
- ``live``: uses ``HttpLLMProvider.from_env()`` (requires ``PLANNER_API_KEY``) to measure real
  generated / repaired / fallback rates and latency.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from . import paths
from .orchestrator import generate_scene
from .providers.llm import HttpLLMProvider, LLMProvider
from .router import OUT_OF_DOMAIN, W2_TEMPLATES, route
from .scenes import load_fallback_scene
from .validation import load_manifest, load_schema, validate

DEFAULT_PROMPTS = Path(__file__).resolve().parents[2] / "evals" / "prompts.txt"


@dataclass
class EvalRow:
    prompt: str
    template: str | None
    source: str
    walkable: bool
    latency_ms: int
    trace_id: str


class GoldFakeLLM:
    """Offline stand-in for the LLM: keyword routes, then returns the routed template's gold scene."""

    def __init__(self) -> None:
        self.calls = 0

    def generate_json(
        self, system: str, user: str, schema: dict[str, Any], *, timeout: float | None = None
    ) -> dict[str, Any]:
        self.calls += 1
        if "dsl_version" in schema.get("properties", {}):
            # Planner or repair call: the planner prompt names the template it is filling.
            template = _prompt_template(user) or "stack_tower"
            return copy.deepcopy(load_fallback_scene(paths.template_fixture_path(template).name))
        # Router call: the user message ends with the question.
        prompt = user.rsplit("Question:", 1)[-1].strip()
        return {"template": route(prompt, None)}


def _prompt_template(user: str) -> str | None:
    """Extract the routed template id from a planner/repair user prompt."""
    for tid in W2_TEMPLATES:
        if f'"id": "{tid}"' in user or f"Template: {tid}" in user:
            return tid
    return None


def load_prompts(path: str | Path | None = None) -> list[str]:
    target = Path(path) if path else DEFAULT_PROMPTS
    prompts: list[str] = []
    for raw in target.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            prompts.append(line)
    return prompts


def percentile(values: list[float], p: float) -> float:
    """Linear-interpolated percentile; 0.0 for an empty list."""
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * p / 100.0
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return float(ordered[int(k)])
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def _rate(count: int, total: int) -> float:
    return count / total if total else 0.0


def run_evals(prompts: list[str], llm: LLMProvider | None = None) -> dict[str, Any]:
    """Run every prompt through ``generate_scene`` and return rows + summary."""
    schema = load_schema()
    rows: list[EvalRow] = []
    for prompt in prompts:
        started = time.monotonic()
        envelope, trace = generate_scene(prompt, llm)
        elapsed_ms = int((time.monotonic() - started) * 1000)
        scene = envelope["scene"]
        walkable = validate(scene, schema, load_manifest(scene["template"])) == []
        rows.append(
            EvalRow(
                prompt=prompt,
                template=trace.template,
                source=envelope["source"],
                walkable=walkable,
                latency_ms=elapsed_ms,
                trace_id=envelope["trace_id"],
            )
        )

    total = len(rows)
    latencies = [r.latency_ms for r in rows]
    sources = {s: sum(1 for r in rows if r.source == s) for s in ("generated", "repaired", "fallback")}
    walkable_count = sum(1 for r in rows if r.walkable)
    by_template: dict[str, dict[str, int]] = {}
    for tid in (*W2_TEMPLATES, OUT_OF_DOMAIN):
        subset = [r for r in rows if (r.template or OUT_OF_DOMAIN) == tid]
        by_template[tid] = {
            "total": len(subset),
            "walkable": sum(1 for r in subset if r.walkable),
            **{s: sum(1 for r in subset if r.source == s) for s in ("generated", "repaired", "fallback")},
        }
    summary = {
        "total": total,
        "walkable": walkable_count,
        "walkable_rate": _rate(walkable_count, total),
        "rates": {s: _rate(n, total) for s, n in sources.items()},
        "counts": sources,
        "latency_ms": {"p50": percentile(latencies, 50), "p95": percentile(latencies, 95)},
        "by_template": by_template,
    }
    return {"summary": summary, "rows": [asdict(r) for r in rows]}


def format_report(result: dict[str, Any], mode: str) -> str:
    s = result["summary"]
    total = s["total"]
    lines = [
        f"Eval report (mode={mode})",
        f"prompts: {total}",
        f"walkable: {s['walkable']}/{total} ({s['walkable_rate'] * 100:.1f}%)",
        f"generated: {s['counts']['generated']}/{total} ({s['rates']['generated'] * 100:.1f}%)",
        f"repaired: {s['counts']['repaired']}/{total} ({s['rates']['repaired'] * 100:.1f}%)",
        f"fallback: {s['counts']['fallback']}/{total} ({s['rates']['fallback'] * 100:.1f}%)",
        f"latency ms: p50={s['latency_ms']['p50']:.1f} p95={s['latency_ms']['p95']:.1f}",
        "by template:",
    ]
    for tid, counts in s["by_template"].items():
        lines.append(
            f"  {tid}: total={counts['total']} walkable={counts['walkable']} "
            f"generated={counts['generated']} repaired={counts['repaired']} fallback={counts['fallback']}"
        )
    return "\n".join(lines)


def format_markdown_report(result: dict[str, Any], mode: str) -> str:
    """Paste-ready Markdown summary for a GitHub issue comment."""
    s = result["summary"]
    total = s["total"]
    rates = s["rates"]
    counts = s["counts"]
    lines = [
        f"### Eval report (`{mode}`)",
        "",
        f"- prompts: **{total}**",
        f"- walkable: **{s['walkable']}/{total} ({s['walkable_rate'] * 100:.1f}%)**",
        f"- generated: **{rates['generated'] * 100:.1f}%** ({counts['generated']}/{total})",
        f"- repaired: **{rates['repaired'] * 100:.1f}%** ({counts['repaired']}/{total})",
        f"- fallback: **{rates['fallback'] * 100:.1f}%** ({counts['fallback']}/{total})",
        f"- latency: p50 **{s['latency_ms']['p50']:.0f} ms**, p95 **{s['latency_ms']['p95']:.0f} ms**",
        "",
        "| template | total | walkable | generated | repaired | fallback |",
        "|---|---|---|---|---|---|",
    ]
    for tid, c in s["by_template"].items():
        lines.append(
            f"| {tid} | {c['total']} | {c['walkable']} | {c['generated']} | {c['repaired']} | {c['fallback']} |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the scene-generation eval prompt set.")
    parser.add_argument("--prompts", default=str(DEFAULT_PROMPTS), help="path to prompts.txt")
    parser.add_argument("--mode", choices=("fake", "live"), default=None,
                        help="fake = offline gold LLM; live = real provider (default: live if PLANNER_API_KEY is set)")
    parser.add_argument("--json", default=None, help="write the full result (summary + rows) to this path")
    parser.add_argument("--markdown", action="store_true",
                        help="print a paste-ready Markdown summary (for the issue comment)")
    args = parser.parse_args(argv)

    prompts = load_prompts(args.prompts)
    mode = args.mode or ("live" if HttpLLMProvider.from_env() else "fake")
    if mode == "live":
        llm = HttpLLMProvider.from_env()
        if llm is None:
            print("error: --mode live requires PLANNER_API_KEY")
            return 2
    else:
        llm = GoldFakeLLM()

    result = run_evals(prompts, llm)
    print(format_markdown_report(result, mode) if args.markdown else format_report(result, mode))
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if result["summary"]["walkable_rate"] == 1.0 else 1
