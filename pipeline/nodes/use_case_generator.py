"""Stage 2: Use Case Generator — multi-agent generate -> critique -> revise loop.

Produces candidate use cases that are explicitly anchored on the session's taught concepts
and target difficulty, then has a critic check the batch for scope, difficulty fit, diversity,
and realism before returning. The loop is internal to the node; the graph is unchanged.
"""

import json

from langchain_core.messages import HumanMessage

from config.llm import get_llm, get_llm_strict, load_prompt, render_prompt
from config.settings import get_settings
from db.memory import query_similar_decisions
from pipeline.agents import build_anchor, run_generate_critique_revise
from pipeline.agents.loop import CritiqueResult
from pipeline.agents.parsing import parse_json_response
from pipeline.state import PipelineState

_PARSE_ERROR_CANDIDATE = [{
    "title": "Parse Error — Regenerate",
    "scenario": "LLM response could not be parsed. Please regenerate.",
    "target_concept": "",
    "api_dependency": "",
    "recommendation": "BAD",
    "recommendation_reason": "LLM output was not valid JSON",
}]


def _format_memory(memory_results) -> str:
    if memory_results and memory_results.get("documents") and memory_results["documents"][0]:
        entries = []
        for doc, meta in zip(memory_results["documents"][0], memory_results["metadatas"][0]):
            decision = meta.get("decision", "UNKNOWN")
            entries.append(f"- [{decision}] {doc[:200]}")
        return "\n".join(entries)
    return "No past decisions available."


def use_case_generator_node(state: PipelineState) -> dict:
    """Generate use case candidates via a generate/critique/revise loop."""
    settings = get_settings()
    context_object = state["context_object"]
    toughness = state.get("toughness", "MEDIUM")
    anchor = build_anchor(context_object, toughness)

    memory_results = query_similar_decisions(
        query_text=context_object.get("session_summary", ""),
        record_type="use_case_decision",
        limit=10,
    )
    memory_context = _format_memory(memory_results)

    avoid_candidates = "None — this is the first batch."
    existing = state.get("use_case_candidates")
    if existing:
        titles = [c.get("title", "") for c in existing]
        avoid_candidates = f"Avoid these previously shown candidates: {', '.join(titles)}"

    gen_template = load_prompt("use_case_generator")
    critic_template = load_prompt("use_case_critic")
    reviser_template = load_prompt("use_case_reviser")

    def generate_fn():
        prompt = render_prompt(
            gen_template,
            memory_context=memory_context,
            avoid_candidates=avoid_candidates,
            num_candidates="5-8",
            **anchor,
        )
        resp = get_llm().invoke([HumanMessage(content=prompt)])
        candidates = parse_json_response(resp.content, default=None)
        if not isinstance(candidates, list) or not candidates:
            return list(_PARSE_ERROR_CANDIDATE)
        return candidates

    def critique_fn(candidates) -> CritiqueResult:
        prompt = render_prompt(
            critic_template,
            candidates=json.dumps(candidates, indent=2),
            **anchor,
        )
        resp = get_llm_strict().invoke([HumanMessage(content=prompt)])
        parsed = parse_json_response(resp.content, default={}) or {}
        return CritiqueResult(
            verdict=parsed.get("verdict", "REVISE"),
            scores=parsed.get("scores", {}) or {},
            issues=parsed.get("issues", []) or [],
            raw=parsed,
        )

    def revise_fn(candidates, critique: CritiqueResult):
        issues = "\n".join(f"- {i}" for i in critique.issues) or "- (see flagged candidates)"
        flags = critique.raw.get("per_candidate_flags", []) or []
        flags_str = "\n".join(
            f"- {f.get('title', '?')}: {f.get('problem', '')}" for f in flags
        ) or "- (none specifically flagged; improve the weakest candidates)"
        prompt = render_prompt(
            reviser_template,
            candidates=json.dumps(candidates, indent=2),
            critic_issues=issues,
            per_candidate_flags=flags_str,
            **anchor,
        )
        resp = get_llm().invoke([HumanMessage(content=prompt)])
        revised = parse_json_response(resp.content, default=None)
        if not isinstance(revised, list) or not revised:
            return candidates  # keep prior batch if the reviser produced junk
        return revised

    def is_acceptable(critique: CritiqueResult) -> bool:
        return critique.verdict == "PASS" and bool(critique.scores) and all(
            isinstance(v, (int, float)) and v >= settings.critic_pass_threshold
            for v in critique.scores.values()
        )

    result = run_generate_critique_revise(
        generate_fn=generate_fn,
        critique_fn=critique_fn,
        revise_fn=revise_fn,
        max_rounds=settings.max_use_case_critic_rounds,
        is_acceptable=is_acceptable,
    )

    critique = result["last_critique"]
    out = {
        "use_case_candidates": result["final_artifact"],
        "use_case_critic_scores": critique.scores,
        "use_case_critic_rounds": result["rounds"],
        "use_case_critic_history": result["history"],
    }
    if not result["passed"]:
        out["errors"] = [
            f"Use-case loop exhausted {result['rounds']} round(s) without full pass; "
            f"best scores={critique.scores}."
        ]
    return out
