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


def build_recommendation_input(
    provided: dict, known_signals: dict | None = None, notes: str | None = None
) -> str:
    """Format the complete requirements as the USER INPUT block for the
    recommend-mode prompt. Scanner output is rendered as structured facts
    only — raw file contents never reach the LLM (Section 10 safety rule)."""
    lines = ["Recommend a database for this project.", "", "Requirements:"]
    for field in REQUIRED_FIELDS:
        lines.append(f"- {field}: {provided[field]}")
    if notes:
        lines += ["", f"Additional notes: {notes}"]
    if known_signals:
        lines += ["", "Structured signals extracted by a local repo scan:"]
        for key, value in known_signals.items():
            lines.append(f"- {key}: {json.dumps(value, ensure_ascii=False)}")
    return "\n".join(lines)
