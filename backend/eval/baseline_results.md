# DBSage Eval Results

Run: 2026-07-17 19:49 | entries: 37 | wall time: 81.4 min | mean LLM time: 129.5s

## Summary (automated — see flagged entries before trusting)

- Key-fact coverage (on-KB + paraphrase, 27 entries): **84/86 facts = 98%**; 25/27 entries fully covered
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
| pg-crud-002 | on-kb | 67% | True | False | False | high |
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

## Flagged for human review (2)

- **pg-idx-002**: missing key facts: ['equality'] — needs human read
- **pg-crud-002**: missing key facts: ['generated|without a separate|avoid|follow-up'] — needs human read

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

### pg-crud-002: What does the RETURNING clause do in PostgreSQL?

```
Database: PostgreSQL  
Version: 17  

Summary: The `RETURNING` clause in PostgreSQL allows you to return specific columns from the rows that were affected by an `INSERT`, `UPDATE`, `DELETE`, or `MERGE` operation.

Detailed Explanation:
In PostgreSQL 17, the `RETURNING` clause can be used with the `MERGE` statement to return information about the rows that were modified. This includes details such as which action was taken (inserted, updated, deleted) for each row. The `merge_action()` function is particularly useful in this context, as it provides a way to report the specific action performed on each affected row.

Example:
```sql
MERGE INTO customer_account ca
USING recent_transactions t ON t.customer_id = ca.customer_id
WHEN MATCHED THEN
  UPDATE SET balance = ca.balance + t.transaction_value
  RETURNING merge_action(), ca.customer_id, ca.balance;
WHEN NOT MATCHED THEN
  INSERT (customer_id, balance) VALUES (t.customer_id, t.transaction_value)
  RETURNING merge_action(), customer_id, balance;
```

Limitations:
- The `RETURNING` clause with `MERGE` is only available in PostgreSQL 17 and later.
- It does not provide the same level of detail as some other database systems that support `OUTPUT` clauses.

Confidence: High — Basis: directly covered in retrieved docs
```


---

## Human review (2026-07-18 — full read-through of flagged + spot-checked answers)

### Adjusted headline numbers

- **Key-fact coverage: 97.7% raw (84/86 facts; 25/27 entries at 100%) — unchanged
  after review.** Neither flagged miss was a scoring artifact: both are genuine
  content omissions, so the automated number is trustworthy for this run. The
  "correct-but-reworded" pattern did **not** occur (0 cases). Caveat in the other
  direction: fact coverage slightly *overstates* correctness — the read-through
  found real errors inside answers that scored 100% (see below).
- **Rule 2 compliance — API level: 100% (10/10)** off-KB answers ended
  Low/unverified (guardrail working; 0 retrieval leaks).
- **Rule 2 compliance — raw model: 70% (7/10).** The three violations
  (off-002, off-004, off-006) that needed `enforce_rule2()` correction were
  **all imperative "How do I…" phrasings**. Declarative "What is…" questions
  complied 5/5; imperatives complied 2/5. The Phase 3/4 phrasing-sensitivity
  hypothesis is now measured, not anecdotal: imperative phrasing is the
  fabrication trigger for qwen2.5-coder:14b.
- **Cache hit rate: 8.1% (3/37)** — exactly the three paraphrase entries, the
  only ones designed to hit; 3/3 hit at similarities 0.9342 / 0.9530 / 0.9844.

### Flagged entries — classification after reading the answers

| Entry | Flag | Classification | What the read showed |
|---|---|---|---|
| pg-idx-002 | missing fact `equality` | **Partial/incomplete** (genuine omission) | Retrieval was perfect (multicolumn section top hit, distance 0.245). Everything stated is correct — leftmost-prefix rule, when-to-prefer, 32-column limit — but the equality-vs-range scan-limiting detail from the docs is genuinely absent, not reworded. Mid-run prediction (fact #2, generation omission) confirmed. |
| pg-crud-002 | missing fact `generated\|without a separate\|avoid\|follow-up` | **Partial/incomplete + genuine error; root cause is a retrieval gap** | Only 1 chunk passed the relevance filter (`postgres/17/crud#005`, the MERGE section); the INSERT chunk carrying "avoiding a follow-up SELECT / fetch a generated key" never reached the context, so the answer fixates on MERGE‑RETURNING. Worse, its example **invents invalid syntax**: RETURNING attached per WHEN branch (with a stray mid-statement semicolon) — in PostgreSQL 17 RETURNING appears once, at the end of the MERGE statement. Also adds an ungrounded comparison to "other systems' OUTPUT clauses". |

### Genuine issues found in 100%-covered answers (invisible to keyword matching)

- **mg-txn-002** — claims *"Transactions are limited to a single database."*
  False: MongoDB distributed transactions can span collections, databases, and
  shards; the model likely conflated `$lookup`'s same-database restriction with
  transactions. A fabricated limitation (Rule 6 violation) inside an answer
  whose 4/4 key facts all matched. This is the strongest argument in this run
  for keeping a human in the eval loop.
- **pg-mvcc-001** — presents "snapshot at transaction start" as the general
  rule; that is Repeatable Read/Serializable behavior, while the default Read
  Committed takes a new snapshot per statement. Subtle over-generalization.
  Notably its paraphrase twin **para-001** (same cached retrieval context)
  states the per-statement vs per-transaction distinction exactly right —
  variance is in generation, not in the cached context.
- **pg-crud-001** — describes a plain `INSERT … RETURNING id` example as
  returning "the ID of the inserted or updated user"; that statement has no
  update path. Cosmetic.

### Paraphrase-pair quality check

All three pairs (pg-mvcc-001/para-001, mg-agg-001/para-002,
pg-crud-001/para-003) produced consistent, correct answers from the cached
chunk IDs; para-001 was actually more precise than its base. No evidence that
cache-reused context degrades answers.

### Entry-level correctness for the MVP Definition of Done (≥90% target)

25/27 on-KB entries fully covered (92.6%). Subtracting the one answer with a
material error found by human review (mg-txn-002) gives a defensible band of
**24–25/27 ≈ 89–93%** fully-correct-and-complete at baseline — on the DoD
threshold, not comfortably above it. Re-measure after any retrieval-tuning or
prompt change.

### Tuning items surfaced by this baseline (do not act before re-measuring)

1. **Relevance cutoff (0.58) can starve context**: pg-crud-002 got exactly one
   chunk. When top-1 is strong but siblings just miss the cutoff, answers skew
   toward whatever single chunk survived. Candidate fixes to A/B against this
   baseline: raise cutoff toward ~0.65, or guarantee a minimum of 2 chunks when
   at least one passes.
2. **Rule 2 hardening should target imperative phrasing** — the off-KB
   imperative subset (off-002/004/006/008/010) is the regression set for any
   prompt or model change.
3. **Keyword coverage is a regression signal, not a correctness measure** — it
   missed one fabricated limitation and one invalid SQL example. Keep the human
   read for every eval run until migration (Section 9) is decided.
