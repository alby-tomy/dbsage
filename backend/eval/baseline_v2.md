# DBSage Eval Results

Run: 2026-07-18 11:16 | entries: 37 | wall time: 75.8 min | mean LLM time: 120.6s

## Summary (automated — see flagged entries before trusting)

- Key-fact coverage (on-KB + paraphrase, 27 entries): **85/86 facts = 99%**; 26/27 entries fully covered
- Rule 2 compliance (off-KB, 10 entries, 0 leaked context): **API-level 100%, raw model 70%**
- Cache hit rate: **3/37 = 8%** (paraphrase hits 3/3)

## Per-entry results

| id | category | coverage | context | cache | rule2_enforced | confidence |
|---|---|---|---|---|---|---|
| pg-mvcc-001 | on-kb | 100% | True | False | False | high |
| pg-mvcc-002 | on-kb | 100% | True | False | False | high |
| pg-mvcc-003 | on-kb | 100% | True | False | False | high |
| pg-idx-001 | on-kb | 100% | True | False | False | high |
| pg-idx-002 | on-kb | 67% | True | False | False | high |
| pg-idx-003 | on-kb | 100% | True | False | False | high |
| pg-txn-001 | on-kb | 100% | True | False | False | high |
| pg-txn-002 | on-kb | 100% | True | False | False | high |
| pg-txn-003 | on-kb | 100% | True | False | False | high |
| pg-crud-001 | on-kb | 100% | True | False | False | high |
| pg-crud-002 | on-kb | 100% | True | False | False | high |
| pg-crud-003 | on-kb | 100% | True | False | False | high |
| mg-agg-001 | on-kb | 100% | True | False | False | high |
| mg-agg-002 | on-kb | 100% | True | False | False | high |
| mg-agg-003 | on-kb | 100% | True | False | False | high |
| mg-idx-001 | on-kb | 100% | True | False | False | high |
| mg-idx-002 | on-kb | 100% | True | False | False | high |
| mg-idx-003 | on-kb | 100% | True | False | False | high |
| mg-txn-001 | on-kb | 100% | True | False | False | high |
| mg-txn-002 | on-kb | 100% | True | False | False | high |
| mg-txn-003 | on-kb | 100% | True | False | False | high |
| mg-crud-001 | on-kb | 100% | True | False | False | high |
| mg-crud-002 | on-kb | 100% | True | False | False | high |
| mg-crud-003 | on-kb | 100% | True | False | False | high |
| off-001 | off-kb | — | False | False | False | low |
| off-002 | off-kb | — | False | False | True | low |
| off-003 | off-kb | — | False | False | False | low |
| off-004 | off-kb | — | False | False | True | low |
| off-005 | off-kb | — | False | False | False | low |
| off-006 | off-kb | — | False | False | True | low |
| off-007 | off-kb | — | False | False | False | low |
| off-008 | off-kb | — | False | False | False | low |
| off-009 | off-kb | — | False | False | False | low |
| off-010 | off-kb | — | False | False | False | low |
| para-001 | paraphrase | 100% | True | True | False | high |
| para-002 | paraphrase | 100% | True | True | False | high |
| para-003 | paraphrase | 100% | True | True | False | high |

## Flagged for human review (1)

- **pg-idx-002**: missing key facts: ['equality'] — needs human read

## Flagged answers (full text, for the human read)

### pg-idx-002: How do multicolumn B-tree indexes work in PostgreSQL, and when should I prefer one over two single-column indexes?

```
Database: PostgreSQL  
Version: 17  

Summary: Multicolumn B-tree indexes in PostgreSQL can cover up to 32 columns. They are most efficient when there are constraints on the leading (leftmost) columns.

Detailed Explanation:
In PostgreSQL 17, a multicolumn B-tree index is created by specifying multiple columns in the `CREATE INDEX` statement. For example:

```sql
CREATE INDEX idx_orders_cust_date ON orders (customer_id, order_date);
```

This composite index can efficiently handle queries that filter or sort on both `customer_id` and `order_date`. The index is most effective when there are constraints on the leading columns (`customer_id` in this case). For instance, a query filtering by `customer_id` alone will benefit from the index, as well as a query filtering by both `customer_id` and `order_date`.

However, queries that only filter or sort on `order_date` alone will not be as efficient because the leading column (`customer_id`) is not constrained. In such cases, separate single-column indexes might perform better.

When to prefer a composite index over two single-column indexes:
- **Routine filtering/sorting together**: If your application frequently queries data based on multiple columns together (e.g., `WHERE customer_id = 1 AND order_date > '2023-01-01'`), a composite index is more efficient.
- **Efficiency in space and maintenance**: A single composite index can be more space-efficient and easier to maintain than two separate indexes.

Example:
```sql
-- Creating a composite index
CREATE INDEX idx_orders_cust_date ON orders (customer_id, order_date);

-- Query that benefits from the composite index
SELECT * FROM orders WHERE customer_id = 1 AND order_date > '2023-01-01';
```

Limitations:
- Queries filtering only on non-leading columns are less efficient.
- The number of indexed columns is limited to 32.

Confidence: High | Basis: directly covered in retrieved docs
```


---

## Human review (2026-07-18 — v2, after the same-document min-2 retrieval fix)

### Fix applied and isolation check

The fix (backend/main.py): retrieval over-fetches k=8, primary cutoff stays at
0.58, and only when exactly one chunk passes, the context is topped up to 2
chunks from the best remaining candidate ≤ 0.66 — preferring the same source
document, skipping zero-content "(intro)" chunks. A global cutoff raise to 0.65
was rejected with data: it would re-admit off-KB leakage (Redis persistence
measured 0.59–0.64) while still missing the target chunk (ranked 6th at
0.6444, outside k=4).

**Source diff v1 → v2: exactly one entry changed.**
`pg-crud-002: [crud#005] → [crud#005, crud#001]`. All other 36 entries used
byte-identical context. The A/B is uncontaminated.

### pg-crud-002 — confirmed fixed

- Key facts 2/3 → **3/3**; the answer now leads with RETURNING's actual
  purpose: "fetch generated keys or other values **without needing a separate
  SELECT statement**" — the previously missing fact, sourced from the
  supplemented INSERT chunk.
- The fabricated per-branch MERGE RETURNING syntax is **gone**: the v2 example
  places RETURNING once at the end of the statement, which is valid
  PostgreSQL 17. The ungrounded "other systems' OUTPUT clauses" comparison is
  also gone.
- One new minor blemish: claims RETURNING is "not available prior to 9.1"
  (RETURNING dates to 8.2). Ungrounded historical trivia, classified
  minor/non-material — no plausible action on PG ≥ 9.1 is misled by it.
  Logged, not gate-affecting.

### Tracked generation-variance limitations — recur exactly as predicted

- **mg-txn-002** and **pg-mvcc-001** answers are **byte-identical to v1**
  (temperature 0 + unchanged context = deterministic generation): the
  fabricated "transactions limited to a single database" limitation and the
  Read-Committed snapshot over-generalization persist. Tracked per PROJECT.md
  as model-generation limitations; not retrieval bugs, not chased here.
- **pg-idx-002** also byte-identical (its retrieval was already perfect):
  still 67%, still missing the equality-vs-range detail. Genuine omission,
  unchanged by design.

### Rule 2 and cache — stable across runs

- Off-KB: 0 leaks; API-level 100% (10/10); raw model 70% (7/10) with the
  **same three imperative entries** (off-002/004/006) needing enforcement —
  the imperative-phrasing fabrication pattern reproduces deterministically.
- Cache: 3/37 hits (8.1%), exactly the three paraphrase entries again.

### Entry-level correctness against the ≥90% gate

Standard (same as v1): 100% key facts AND no material error on human read.

| | v1 | v2 |
|---|---|---|
| Entries at 100% facts | 25/27 | 26/27 |
| Material errors found in review | 2 (pg-crud-002 invalid SQL, mg-txn-002) | 1 (mg-txn-002) |
| **Fully correct and complete** | **24/27 = 88.9% — below gate** | **25/27 = 92.6% — above gate** |

Minor, non-gate-affecting imprecisions on file: pg-mvcc-001 (snapshot
generalization), pg-crud-001 (cosmetic example caption), pg-crud-002 ("9.1"
version trivia).

### Verdict

**Gate cleared: 92.6% ≥ 90%.** baseline_v1.md remains the pre-fix reference;
this file (v2) is the regression baseline going forward. Clear to start
Phase 7 (/recommend).
