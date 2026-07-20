"""Structured recommendation logic (Phase 7, PROJECT.md Section 7 recommend mode).

The deterministic half of recommend mode lives here, not in the model:
- the required-inputs check (FR4: never guess silently) blocks the LLM call
  until every required field is present, and produces the ask-only-for-missing
  question list in code;
- repo-scan signals pre-fill only the fields static code can actually inform
  (stack constraints, data shape) — scale, consistency, and access patterns
  are never scanner-derivable and are always asked (Section 10, Phase 7).
The LLM does the scoring and tradeoff reasoning once inputs are complete.
"""

import json
import re

REQUIRED_FIELDS: dict[str, str] = {
    "data_shape": "What shape is the data? (relational entities, documents, "
    "key-value, graph, vectors — and roughly how many entity types)",
    "access_patterns": "What are the access patterns? (read/write ratio, and "
    "the kinds of queries: point lookups, complex joins, aggregations, search)",
    "scale": "What scale now and projected? (data volume, requests/sec, "
    "expected growth)",
    "consistency": "What are the consistency requirements? (strong/ACID "
    "transactions vs tolerance for eventual consistency)",
    "stack_constraints": "What are the team/stack constraints? (languages, "
    "existing infra, ops capacity, managed vs self-hosted preferences)",
}

# Fields no static scan can determine — asked conversationally even after a
# repo scan. The scanner narrows the question list; it never eliminates it.
NEVER_SCANNED = ("access_patterns", "scale", "consistency")


def missing_fields(provided: dict) -> list[str]:
    """Required fields that are absent or blank, in canonical order."""
    return [
        field
        for field in REQUIRED_FIELDS
        if not str(provided.get(field) or "").strip()
    ]


def merge_signals(requirements: dict, known_signals: dict | None) -> dict:
    """Pre-fill requirement fields the repo scan can inform.

    Never overrides anything the user stated explicitly, and never touches
    the NEVER_SCANNED fields.
    """
    merged = {k: v for k, v in requirements.items() if str(v or "").strip()}
    if not known_signals:
        return merged

    if not merged.get("stack_constraints"):
        parts = []
        if known_signals.get("languages"):
            parts.append("languages: " + ", ".join(known_signals["languages"]))
        if known_signals.get("existing_db_deps"):
            parts.append(
                "existing DB dependencies: "
                + ", ".join(known_signals["existing_db_deps"])
            )
        if known_signals.get("orm_detected"):
            parts.append(f"ORM: {known_signals['orm_detected']}")
        if known_signals.get("existing_infra"):
            parts.append(
                "existing DB infra: " + "; ".join(known_signals["existing_infra"])
            )
        if parts:
            merged["stack_constraints"] = "(from repo scan) " + "; ".join(parts)

    if not merged.get("data_shape") and (
        known_signals.get("entity_count") or known_signals.get("relationship_hints")
    ):
        shape = [f"~{known_signals.get('entity_count', '?')} entity types"]
        if known_signals.get("relationship_hints"):
            shape.append(
                "relationships: " + "; ".join(known_signals["relationship_hints"][:8])
            )
        merged["data_shape"] = "(from repo scan) " + ", ".join(shape)

    return merged


def questions_for(missing: list[str]) -> dict[str, str]:
    return {field: REQUIRED_FIELDS[field] for field in missing}


def build_recommendation_input(provided: dict, notes: str | None = None) -> str:
    """Format the complete requirements as the USER INPUT block for the
    recommend-mode prompt. Repo-scan signals are NOT included here — they go
    into the mode block's KNOWN SIGNALS slot (Section 7) via format_signals()."""
    lines = ["Recommend a database for this project.", "", "Requirements:"]
    for field in REQUIRED_FIELDS:
        lines.append(f"- {field}: {provided[field]}")
    if notes:
        lines += ["", f"Additional notes: {notes}"]
    return "\n".join(lines)


def format_signals(known_signals: dict | None) -> str:
    """Render known_signals for the KNOWN SIGNALS prompt slot — structured
    facts only, raw file contents never reach the LLM (Section 10 safety rule)."""
    if not known_signals:
        return "(none)"
    return "\n".join(
        f"- {key}: {json.dumps(value, ensure_ascii=False)}"
        for key, value in known_signals.items()
    )


# --- Score-table arithmetic enforcement (Section 7: same pattern as
# enforce_rule2 — LLMs are unreliable at arithmetic, so the weighted total is
# recomputed in code and the model's stated total is overridden). The model's
# internal weights are unknowable, so the deterministic recomputation is the
# equal-weight sum (8 dimensions, max 80); the total column is relabeled
# "(recomputed)" to make the override visible.

DIMENSION_MARKERS = (
    "consistency", "scalab", "latency", "operational", "cost",
    "familiar", "flexib", "transaction",
)
_NUMERIC_CELL_RE = re.compile(r"^\s*(10|[1-9])(\.\d+)?\s*$")


def _split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_separator(cells: list[str]) -> bool:
    return all(re.fullmatch(r"[-: ]+", cell or "-") for cell in cells)


def enforce_scores(answer: str) -> tuple[str, dict]:
    """Recompute the score table's weighted total in code.

    Returns (possibly-rewritten answer, report). Report statuses:
    ok           — all score cells numeric 1-10; totals recomputed/overridden
    non_numeric  — at least one score cell violates the numeric-only rule
    no_table     — no recognizable score table found
    """
    lines = answer.splitlines()
    header_idx, dim_cols, total_col = None, [], None
    for i, line in enumerate(lines):
        if "|" not in line:
            continue
        cells = _split_row(line)
        lowered = [c.lower() for c in cells]
        dims = [
            idx for idx, cell in enumerate(lowered)
            if any(marker in cell for marker in DIMENSION_MARKERS)
        ]
        totals = [idx for idx, cell in enumerate(lowered) if "total" in cell]
        if len(dims) >= 5 and totals:
            header_idx, dim_cols, total_col = i, dims, totals[0]
            break
    if header_idx is None:
        return answer, {"status": "no_table"}

    report = {
        "status": "ok",
        "recomputed_totals": {},
        "model_totals": {},
        "overridden": False,
        "non_numeric_cells": [],
    }
    header_cells = _split_row(lines[header_idx])
    if "(recomputed)" not in header_cells[total_col].lower():
        header_cells[total_col] += " (recomputed)"
    lines[header_idx] = "| " + " | ".join(header_cells) + " |"

    for i in range(header_idx + 1, len(lines)):
        if "|" not in lines[i]:
            break
        cells = _split_row(lines[i])
        if _is_separator(cells) or len(cells) <= max(dim_cols + [total_col]):
            continue
        candidate = cells[0]
        scores = []
        for idx in dim_cols:
            match = _NUMERIC_CELL_RE.match(cells[idx])
            if not match:
                report["non_numeric_cells"].append(f"{candidate}/{cells[idx]!r}")
            else:
                scores.append(float(match.group(0)))
        if report["non_numeric_cells"]:
            report["status"] = "non_numeric"
            continue
        total = sum(scores)
        total_str = str(int(total)) if total == int(total) else f"{total:.1f}"
        report["model_totals"][candidate] = cells[total_col]
        report["recomputed_totals"][candidate] = total_str
        if cells[total_col] != total_str:
            report["overridden"] = True
        cells[total_col] = total_str
        lines[i] = "| " + " | ".join(cells) + " |"

    if report["status"] == "non_numeric":
        # Both attempts may leave word cells; never present the model's own
        # total as verified — relabel it instead of silently keeping it.
        header_cells = _split_row(lines[header_idx])
        header_cells[total_col] = re.sub(
            r"\s*\(recomputed\)", "", header_cells[total_col]
        ) + " (unverified — model-stated)"
        lines[header_idx] = "| " + " | ".join(header_cells) + " |"
        return "\n".join(lines), report
    return "\n".join(lines), report
