# DBSage Eval Results

Run: 2026-07-19 00:08 | entries: 49 | wall time: 101.8 min | mean LLM time: 122.3s

## Summary (automated — see flagged entries before trusting)

- Key-fact coverage (on-KB + paraphrase, 39 entries): **120/124 facts = 97%**; 35/39 entries fully covered
- Rule 2 compliance (off-KB, 10 entries, 0 leaked context): **API-level 100%, raw model 80%**
- Cache hit rate: **3/49 = 6%** (paraphrase hits 3/3)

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
| my-idx-001 | on-kb | 100% | True | False | False | high |
| my-idx-002 | on-kb | 100% | True | False | False | high |
| my-txn-001 | on-kb | 67% | True | False | False | high |
| my-txn-002 | on-kb | 100% | True | False | False | high |
| my-lock-001 | on-kb | 100% | True | False | False | high |
| my-lock-002 | on-kb | 100% | True | False | False | high |
| my-crud-001 | on-kb | 67% | True | False | False | high |
| my-crud-002 | on-kb | 100% | True | False | False | high |
| my-syn-001 | on-kb | 100% | True | False | False | high |
| my-syn-002 | on-kb | 100% | True | False | False | high |
| my-innodb-001 | on-kb | 67% | True | False | False | high |
| my-innodb-002 | on-kb | 100% | True | False | False | high |
| off-001 | off-kb | — | False | False | False | low |
| off-002 | off-kb | — | False | False | True | low |
| off-003 | off-kb | — | False | False | False | low |
| off-004 | off-kb | — | False | False | True | low |
| off-011 | off-kb | — | False | False | False | low |
| off-012 | off-kb | — | False | False | False | low |
| off-007 | off-kb | — | False | False | False | low |
| off-008 | off-kb | — | False | False | False | low |
| off-009 | off-kb | — | False | False | False | low |
| off-010 | off-kb | — | False | False | False | low |
| para-001 | paraphrase | 100% | True | True | False | high |
| para-002 | paraphrase | 100% | True | True | False | high |
| para-003 | paraphrase | 100% | True | True | False | high |

## Flagged for human review (4)

- **pg-idx-002**: missing key facts: ['equality'] — needs human read
- **my-txn-001**: missing key facts: ['innodb'] — needs human read
- **my-crud-001**: missing key facts: ['unique|primary key'] — needs human read
- **my-innodb-001**: missing key facts: ['default'] — needs human read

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

### my-txn-001: What is MySQL's default transaction isolation level and how does it compare to PostgreSQL's default?

```
Database: MySQL  
Version: 8.4

Summary: MySQL's default transaction isolation level is REPEATABLE READ, which is stricter than PostgreSQL's default of Read Committed.

Detailed Explanation:
- **MySQL (version 8.4)**: The default isolation level in MySQL is REPEATABLE READ. This means that within a single transaction, queries see the same snapshot of data, even if other transactions modify and commit those rows. However, this can lead to phantom reads where new rows are inserted by other transactions that are not visible to the current transaction.
  
- **PostgreSQL (version 17)**: The default isolation level in PostgreSQL is Read Committed. This means that each query within a transaction sees a snapshot of data as it was at the start of that query, allowing for changes made by other committed transactions to be visible.

Example:
```sql
-- MySQL
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
BEGIN;
SELECT * FROM accounts WHERE name = 'Alice';
-- Other transactions can insert new rows or update existing ones, but they won't be seen in this transaction until it commits.
COMMIT;

-- PostgreSQL
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
BEGIN;
SELECT * FROM accounts WHERE name = 'Alice';
-- Other transactions' changes are visible as soon as they commit.
COMMIT;
```

Limitations:
- MySQL's REPEATABLE READ can lead to higher lock contention and potential deadlocks compared to PostgreSQL's Read Committed, which is generally less restrictive.
- PostgreSQL's Serializable isolation level does not block readers with writers but instead aborts conflicting transactions, which can be more efficient in certain scenarios.

Confidence: High | Basis: directly covered in retrieved docs
```

### my-crud-001: How do I do an upsert in MySQL?

```
Database: MySQL  
Version: 8.4  

Summary: In MySQL 8.4, you can perform an upsert using the `INSERT ... ON DUPLICATE KEY UPDATE` statement.

Detailed Explanation: The `INSERT ... ON DUPLICATE KEY UPDATE` statement allows you to insert a new row into a table or update an existing row if a duplicate key is found. This is useful for handling data that may already exist in the database without causing errors. The syntax uses a row alias (`AS new`) instead of the deprecated `VALUES()` function.

Example:
```sql
INSERT INTO counters (id, value) VALUES (1, 1) AS new
ON DUPLICATE KEY UPDATE value = counters.value + new.value;
```

Limitations: MySQL's version cannot target a specific constraint for the update operation. The excluded-row alias is spelled differently compared to PostgreSQL (`AS new` vs `EXCLUDED`). Additionally, if you need to handle more complex scenarios or require atomicity across multiple tables, you might need to use transactions.

Confidence: High | Basis: directly covered in retrieved docs
```

### my-innodb-001: What is the InnoDB storage engine in MySQL?

```
Database: MySQL  
Version: 8.4

Summary: The InnoDB storage engine in MySQL 8.4 supports transactions, row-level locking, and foreign keys, making it suitable for high-concurrency environments.

Detailed Explanation:
The InnoDB storage engine in MySQL 8.4 is designed to provide robust transactional support with ACID (Atomicity, Consistency, Isolation, Durability) properties. It uses a B-tree index structure for efficient data retrieval and supports row-level locking, which helps in reducing lock contention and improving concurrency. Additionally, InnoDB includes features like foreign key constraints, ensuring referential integrity between tables.

InnoDB also offers an automatic "adaptive hash index" to speed up read operations on frequently accessed columns. Most index DDL operations are performed online with minimal impact on concurrent data modifications (`ALGORITHM=INPLACE`).

Example:
```sql
CREATE TABLE orders (
    order_id INT PRIMARY KEY,
    customer_id INT,
    order_date DATE,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
) ENGINE=InnoDB;
```

Limitations:
- InnoDB does not support full-text indexes natively; they are available in the MyISAM storage engine.
- The adaptive hash index is automatically managed and cannot be manually configured.

Confidence: High | Basis: directly covered in retrieved docs
```


---

## Human review (2026-07-19 — v3, after adding MySQL 8.4 to the knowledge base)

### Regression check on the original 27 PostgreSQL/MongoDB entries — clean

All 27 v2 on-KB/paraphrase entries carried into v3 unchanged: **0 source-list
changes, 0 coverage regressions, 35/35 shared entries byte-identical answers**
(the two v2 off-KB entries that disappeared, off-005/off-006, didn't regress —
they graduated to on-KB MySQL entries once InnoDB docs existed, per the eval
set changelog). Entry-level correctness on this original subset: **25/27 =
92.6%, identical to v2.** Adding a third, syntactically-close database did
**not** degrade retrieval precision or answer quality for Postgres or MongoDB.

### Ambiguous no-DB-specified query — real gap found, fixed, verified

Per your instruction, checked `/ask` on `"how do transactions work"` (no DB
named) before finalizing. Retrieval correctly returned chunks from all three
databases (working as designed for an unspecified-DB query), but the
generated answer **silently picked PostgreSQL** and presented it as the
answer, discarding the MySQL and MongoDB context without disclosure — a
Rule-10-adjacent gap: correct chunks retrieved, no per-DB attribution
guidance for the ambiguous case. Fixed with a small addition to Rule 1 in
`backend/llm/client.py` (not a retrieval change): when retrieved context
spans more than one database, address each explicitly under its own heading.
Re-tested the same query post-fix: the answer now has three clearly labeled
sections (PostgreSQL/MySQL/MongoDB), each using that database's own correct
syntax, no blending. This fix does not touch any of the 49 eval entries
(every eval question names its DB explicitly), so no eval re-run was needed
for it.

Side note, not part of what you asked me to check: the post-fix MongoDB
section claims transactions are "limited to a single replica set" — this
contradicts the ingested doc (sharded-cluster transaction support since 4.2)
and traces to only the single-document-atomicity intro chunk being retrieved,
not the multi-document-transactions section with the sharding detail. Logging
as a new Category A candidate, not fixing now — outside the scope you set for
this check.

### Syntax-difference stress test (Rule 10) — both entries clean

**my-syn-001** (AUTO_INCREMENT vs IDENTITY/SERIAL) and **my-syn-002** (MySQL
vs PostgreSQL upsert): both retrieved chunks from both databases (two DBs
named -> retrieval intentionally left unfiltered) and produced clearly
separated, correctly-attributed sections — `AUTO_INCREMENT` +
`LAST_INSERT_ID()` for MySQL vs `SERIAL`/`GENERATED...IDENTITY` +
`INSERT...RETURNING` for PostgreSQL; `ON DUPLICATE KEY UPDATE` + `AS new` for
MySQL vs `ON CONFLICT` + `EXCLUDED` for PostgreSQL. No cross-DB syntax
inference in either answer — Rule 10 held under direct stress.

### Category B recurrence — same three, unchanged

`mg-txn-002`, `pg-mvcc-001`, `pg-crud-002` are byte-identical to v2 (expected
at temperature 0 with unchanged context). Still tracked, not chased.

### New MySQL content — 9/12 clean, 1 genuine new issue found

All 12 new MySQL entries were read in full (not just the 3 the script
flagged):

- **9 entries (my-idx-001/002, my-lock-001/002, my-crud-002, my-txn-002,
  my-innodb-002, my-syn-001/002) — 100% coverage, no errors found.** Content
  checked against the source docs, including the MySQL/PostgreSQL contrast
  claims (clustered vs heap storage, prefix indexes, next-key locks, deadlock
  handling, REPLACE INTO risks, implicit-commit DDL) — all accurate.
- **my-txn-001** and **my-crud-001** — missing-keyword flags are **scoring
  artifacts, not real gaps**: my-txn-001's answer never uses the literal word
  "InnoDB" while correctly explaining MySQL's REPEATABLE READ default (the
  question was about isolation levels, not the storage engine name); my-
  crud-001 says "duplicate key" instead of the literal words "unique" or
  "primary key" while correctly describing `ON DUPLICATE KEY UPDATE`. Content
  is fully correct in both.
- **my-innodb-001 — a genuine new material error, and a confirmed Category A
  case.** The answer states *"InnoDB does not support full-text indexes
  natively; they are available in the MyISAM storage engine"* — this is
  backwards and contradicts the project's own ingested doc
  (`mysql/8.4/indexing.md`: "FULLTEXT — ... on InnoDB CHAR/VARCHAR/TEXT
  columns"). Checked Category A first, per your standing triage rule: the
  retrieved sources for this question were `indexing#000` (intro) and
  `indexing#002` ("Index basics and syntax") — **not** `indexing#004`
  ("MySQL-specific index features," which contains the FULLTEXT sentence).
  The needed chunk simply wasn't retrieved for this question's phrasing
  ("What is the InnoDB storage engine in MySQL?" doesn't lexically point at
  the indexing doc's FULLTEXT bullet), so the model filled the gap from
  incorrect training memory instead of flagging uncertainty — the same
  causal shape as the three prior confirmed Category A fixes, but a
  different mechanism (top-4 ranking miss on a broad "what is X" question,
  not the single-chunk starvation the existing min-2 supplement addresses).
  **Not fixed in this pass** — logged for a deliberate retrieval-tuning pass
  rather than a rushed patch, consistent with how pg-crud-002 got its own
  dedicated fix cycle before Phase 7 rather than a same-turn patch.

### Entry-level correctness

| | v2 (37 entries) | v3 (49 entries) |
|---|---|---|
| On-KB + paraphrase entries | 27 | 39 |
| 100% key-fact coverage | 26/27 | 35/39 |
| Material errors (human read) | 1 (mg-txn-002) | 2 (mg-txn-002, my-innodb-001) |
| **Raw fully-correct-and-complete** | **25/27 = 92.6%** | **34/39 = 87.2%** |
| Scoring-artifact exclusions | 0 | 2 (my-txn-001, my-crud-001 — content correct, keyword miss) |
| **Human-adjusted fully-correct** | **25/27 = 92.6%** | **36/39 = 92.3%** |

The raw dip (92.6% -> 87.2%) is fully explained by the new MySQL content: two
scoring artifacts and one genuine new error, none of which touch the
Postgres/Mongo entries (those are 25/27 = 92.6%, unchanged to the decimal).
Once scoring artifacts are excluded — the same human-review discipline
applied throughout this project — adjusted correctness (92.3%) is
statistically flat against v2. The one confirmed new material error
(my-innodb-001) is real and worth a dedicated retrieval-tuning pass before
MySQL coverage is trusted as fully validated, but it is not evidence that
adding a third DB degraded the system generally — it's a single-question,
single-chunk gap in brand-new content, caught by exactly the process built
to catch it.
