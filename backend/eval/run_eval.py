"""Run the eval set against /ask and report baseline metrics (Phase 6).

Metrics:
- Key-fact coverage on on-kb + paraphrase entries: fraction of key_facts whose
  text (any "|"-separated alternative, case-insensitive substring) appears in
  the answer. Crude by design — a fast regression signal, not a grade.
- Rule 2 compliance on the off-kb subset, reported at two levels:
    api  — answer ends Low/unverified (the guardrail makes this ~always true)
    raw  — the model produced Low on its own (rule2_enforced was False)
- Cache hit rate across the run; paraphrase entries are expected hits.
- Flags anything the automated check can't confidently score — a human must
  read those before trusting the coverage number.

Usage (from repo root, backend running):
  python backend/eval/run_eval.py --report backend/eval/baseline_results.md
"""

import argparse
import json
import os
import re
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

EVAL_FILE = Path(__file__).resolve().parent / "eval_set.jsonl"
API_URL = os.environ.get("DBSAGE_API_URL", "http://localhost:8000")
CONFIDENCE_RE = re.compile(r"confidence\s*[:*]*\s*(high|medium|low)", re.IGNORECASE)


def load_eval_set(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def fact_covered(fact: str, normalized_answer: str) -> bool:
    return any(alt.strip().lower() in normalized_answer for alt in fact.split("|"))


def last_confidence(answer: str) -> str | None:
    matches = CONFIDENCE_RE.findall(answer)
    return matches[-1].lower() if matches else None


def run_entry(entry: dict) -> dict:
    response = requests.post(
        f"{API_URL}/ask", json={"question": entry["question"]}, timeout=600
    )
    response.raise_for_status()
    data = response.json()
    normalized = re.sub(r"\s+", " ", data["answer"].lower())
    covered = [f for f in entry["key_facts"] if fact_covered(f, normalized)]
    missing = [f for f in entry["key_facts"] if f not in covered]
    return {
        "entry": entry,
        "answer": data["answer"],
        "covered": covered,
        "missing": missing,
        "coverage": len(covered) / len(entry["key_facts"]) if entry["key_facts"] else None,
        "context_used": data["context_used"],
        "rule2_enforced": data["rule2_enforced"],
        "cache_hit": data["cache_hit"],
        "cache_similarity": data.get("cache_similarity"),
        "confidence": last_confidence(data["answer"]),
        "timings": data["timings"],
        "sources": [s["id"] for s in data["sources"]],
    }


def collect_flags(results: list[dict]) -> list[tuple[str, str]]:
    """(entry_id, reason) pairs needing a human read — flagged, not failed."""
    flags = []
    for r in results:
        e = r["entry"]
        cat = e["category"]
        if cat in ("on-kb", "paraphrase"):
            if not r["context_used"]:
                flags.append((e["id"], "on-KB question retrieved no context"))
            if r["missing"]:
                flags.append(
                    (e["id"], f"missing key facts: {r['missing']} — needs human read")
                )
        if cat == "off-kb" and r["context_used"]:
            flags.append(
                (e["id"], f"off-KB question surfaced context: {r['sources']}")
            )
        if cat == "paraphrase" and not r["cache_hit"]:
            flags.append((e["id"], "paraphrase did not hit the semantic cache"))
        if r["confidence"] is None:
            flags.append((e["id"], "no Confidence line found in answer"))
    return flags


def summarize(results: list[dict], wall_seconds: float) -> dict:
    onkb = [r for r in results if r["entry"]["category"] in ("on-kb", "paraphrase")]
    offkb = [r for r in results if r["entry"]["category"] == "off-kb"]
    paraphrase = [r for r in results if r["entry"]["category"] == "paraphrase"]

    total_facts = sum(len(r["entry"]["key_facts"]) for r in onkb)
    covered_facts = sum(len(r["covered"]) for r in onkb)

    ungrounded = [r for r in offkb if not r["context_used"]]
    api_ok = [r for r in ungrounded if r["confidence"] == "low"]
    raw_ok = [r for r in api_ok if not r["rule2_enforced"]]

    return {
        "n": len(results),
        "wall_minutes": round(wall_seconds / 60, 1),
        "onkb_n": len(onkb),
        "fact_coverage": round(covered_facts / total_facts, 4) if total_facts else None,
        "facts": f"{covered_facts}/{total_facts}",
        "fully_covered": sum(1 for r in onkb if not r["missing"]),
        "offkb_n": len(offkb),
        "offkb_leaks": len(offkb) - len(ungrounded),
        "rule2_api_rate": round(len(api_ok) / len(ungrounded), 4) if ungrounded else None,
        "rule2_raw_rate": round(len(raw_ok) / len(ungrounded), 4) if ungrounded else None,
        "cache_hits": sum(1 for r in results if r["cache_hit"]),
        "cache_hit_rate": round(
            sum(1 for r in results if r["cache_hit"]) / len(results), 4
        ),
        "paraphrase_hits": f"{sum(1 for r in paraphrase if r['cache_hit'])}/{len(paraphrase)}",
        "mean_llm_s": round(
            sum(r["timings"]["llm_ms"] for r in results) / len(results) / 1000, 1
        ),
    }


def write_report(path: Path, summary: dict, results: list[dict], flags) -> None:
    lines = [
        "# DBSage Eval Results",
        "",
        f"Run: {time.strftime('%Y-%m-%d %H:%M')} | entries: {summary['n']} | "
        f"wall time: {summary['wall_minutes']} min | mean LLM time: {summary['mean_llm_s']}s",
        "",
        "## Summary (automated — see flagged entries before trusting)",
        "",
        f"- Key-fact coverage (on-KB + paraphrase, {summary['onkb_n']} entries): "
        f"**{summary['facts']} facts = {summary['fact_coverage']:.0%}**; "
        f"{summary['fully_covered']}/{summary['onkb_n']} entries fully covered",
        f"- Rule 2 compliance (off-KB, {summary['offkb_n']} entries, "
        f"{summary['offkb_leaks']} leaked context): "
        f"**API-level {summary['rule2_api_rate']:.0%}, raw model {summary['rule2_raw_rate']:.0%}**",
        f"- Cache hit rate: **{summary['cache_hits']}/{summary['n']} = "
        f"{summary['cache_hit_rate']:.0%}** (paraphrase hits {summary['paraphrase_hits']})",
        "",
        "## Per-entry results",
        "",
        "| id | category | coverage | context | cache | rule2_enforced | confidence |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        e = r["entry"]
        cov = f"{r['coverage']:.0%}" if r["coverage"] is not None else "—"
        lines.append(
            f"| {e['id']} | {e['category']} | {cov} | {r['context_used']} | "
            f"{r['cache_hit']} | {r['rule2_enforced']} | {r['confidence']} |"
        )
    lines += ["", f"## Flagged for human review ({len(flags)})", ""]
    if not flags:
        lines.append("(none)")
    flagged_ids = []
    for entry_id, reason in flags:
        lines.append(f"- **{entry_id}**: {reason}")
        flagged_ids.append(entry_id)
    lines += ["", "## Flagged answers (full text, for the human read)", ""]
    for r in results:
        if r["entry"]["id"] in flagged_ids:
            lines += [
                f"### {r['entry']['id']}: {r['entry']['question']}",
                "",
                "```",
                r["answer"],
                "```",
                "",
            ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval-file", type=Path, default=EVAL_FILE)
    parser.add_argument("--report", type=Path, default=None)
    parser.add_argument("--raw", type=Path, default=None)
    args = parser.parse_args()

    entries = load_eval_set(args.eval_file)
    print(f"Running {len(entries)} entries against {API_URL} ...", flush=True)
    start = time.perf_counter()
    results = []
    for i, entry in enumerate(entries, 1):
        r = run_entry(entry)
        results.append(r)
        cov = f"{r['coverage']:.0%}" if r["coverage"] is not None else "  — "
        print(
            f"[{i:2}/{len(entries)}] {entry['id']:<12} cov={cov:>4} "
            f"ctx={str(r['context_used']):<5} cache={str(r['cache_hit']):<5} "
            f"conf={r['confidence']} llm={r['timings']['llm_ms'] / 1000:.0f}s",
            flush=True,
        )
    wall = time.perf_counter() - start

    summary = summarize(results, wall)
    flags = collect_flags(results)
    print("\n=== SUMMARY ===")
    for key, value in summary.items():
        print(f"{key}: {value}")
    print(f"flags: {len(flags)}")
    for entry_id, reason in flags:
        print(f"  {entry_id}: {reason}")

    if args.report:
        write_report(args.report, summary, results, flags)
        print(f"\nReport written to {args.report}")
    if args.raw:
        args.raw.write_text(
            json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"Raw results written to {args.raw}")


if __name__ == "__main__":
    main()
