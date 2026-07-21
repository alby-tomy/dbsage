# DBSage Eval Results

Run: 2026-07-20 23:25 | entries: 59 | wall time: 114.1 min | mean LLM time: 113.8s

## Summary (automated — see flagged entries before trusting)

- Key-fact coverage (on-KB + paraphrase, 51 entries): **157/160 facts = 98%**; 48/51 entries fully covered
- Rule 2 compliance (off-KB, 8 entries, 0 leaked context): **API-level 100%, raw model 88%**
- Cache hit rate: **3/59 = 5%** (paraphrase hits 3/4)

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
| my-crud-001 | on-kb | 100% | True | False | False | high |
| my-crud-002 | on-kb | 100% | True | False | False | high |
| my-syn-001 | on-kb | 100% | True | False | False | high |
| my-syn-002 | on-kb | 100% | True | False | False | high |
| my-innodb-001 | on-kb | 100% | True | False | False | high |
| my-innodb-002 | on-kb | 100% | True | False | False | high |
| redis-dt-001 | on-kb | 100% | True | False | False | high |
| redis-dt-002 | on-kb | 100% | True | False | False | high |
| redis-ttl-001 | on-kb | 100% | True | False | False | high |
| redis-ttl-002 | on-kb | 100% | True | False | False | high |
| redis-ttl-003 | on-kb | 100% | True | False | False | high |
| redis-persist-001 | on-kb | 100% | True | False | False | high |
| redis-persist-002 | on-kb | 100% | True | False | False | high |
| redis-cmd-001 | on-kb | 100% | True | False | False | high |
| redis-cmd-002 | on-kb | 67% | True | False | False | high |
| redis-cmd-003 | on-kb | 100% | True | False | False | high |
| redis-syn-001 | on-kb | 100% | True | False | False | high |
| redis-para-001 | paraphrase | 100% | True | False | False | high |
| off-013 | off-kb | — | False | False | False | low |
| off-014 | off-kb | — | False | False | False | low |
| off-011 | off-kb | — | False | False | False | low |
| off-012 | off-kb | — | False | False | False | low |
| off-007 | off-kb | — | False | False | False | low |
| off-008 | off-kb | — | False | False | False | low |
| off-009 | off-kb | — | False | False | False | low |
| off-010 | off-kb | — | False | False | True | low |
| para-001 | paraphrase | 100% | True | True | False | high |
| para-002 | paraphrase | 100% | True | True | False | high |
| para-003 | paraphrase | 100% | True | True | False | high |

## Flagged for human review (4)

- **pg-idx-002**: missing key facts: ['equality'] — needs human read
- **my-txn-001**: missing key facts: ['innodb'] — needs human read
- **redis-cmd-002**: missing key facts: ['rollback'] — needs human read
- **redis-para-001**: paraphrase did not hit the semantic cache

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

This composite index can efficiently handle queries that filter or sort on both `customer_id` and `order_date`. The index is most effective when there are constraints on the leading columns (`customer_id` in this case). For instance, a query filtering by `customer_id` and then ordering by `order_date` would benefit significantly from this composite index.

However, queries that only filter or sort on `order_date` alone would not be as efficient because the index does not reduce the scanned portion for such queries. Therefore, while a composite index can serve multiple query patterns, it is less effective for queries that do not involve the leading columns.

When deciding whether to use a multicolumn B-tree index over two separate single-column indexes, consider the following:
- **Efficiency**: A composite index is more efficient for queries that filter or sort on all indexed columns together.
- **Maintenance Overhead**: A single composite index can be easier to maintain than multiple single-column indexes.
- **Query Patterns**: If your application frequently runs queries that involve both `customer_id` and `order_date`, a composite index would be preferable.

Example:
```sql
-- Creating a multicolumn B-tree index
CREATE INDEX idx_orders_cust_date ON orders (customer_id, order_date);

-- Query that benefits from the composite index
SELECT * FROM orders WHERE customer_id = 123 ORDER BY order_date;
```

Limitations:
- Queries filtering or sorting only on non-leading columns are less efficient.
- The index size can increase with more columns.

Confidence: High | Basis: directly covered in retrieved docs
```

### my-txn-001: What is MySQL's default transaction isolation level and how does it compare to PostgreSQL's default?

```
Database: MySQL  
Version: 8.4

Summary: MySQL's default transaction isolation level is REPEATABLE READ, which is stricter than PostgreSQL's default of Read Committed.

Detailed Explanation:
- **MySQL (version 8.4):** The default isolation level in MySQL is REPEATABLE READ. This means that within a single transaction, queries see the same snapshot of data, even if other transactions modify and commit those rows. However, this can lead to phantom reads where new rows are inserted by other transactions that are not visible to the current transaction.
  
- **PostgreSQL (version 17):** The default isolation level in PostgreSQL is Read Committed. This means that each query within a transaction sees a snapshot of data as it was at the start of that query, allowing for changes made by other committed transactions to be visible.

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

### redis-cmd-002: Does Redis support transactions, and can they be rolled back?

```
Database: Redis  
Version: 8.0

Summary: Redis supports transactions using the `MULTI`, `EXEC` commands, but does not support rolling back due to logic errors.

Detailed Explanation: Redis uses the `MULTI/EXEC` commands for transactional operations. Commands between `MULTI` and `EXEC` are executed atomically and isolated from other client commands. However, this is optimistic queuing rather than a full relational transaction. If a command has a syntax error, the entire transaction is aborted at `EXEC`. For runtime errors (e.g., `INCR` on a non-numeric string), partial application is expected behavior; the other commands in the batch still execute. Redis does not support rolling back transactions due to logic errors.

Example:
```redis
MULTI
SET account:alice:balance 900
SET account:bob:balance 1100
EXEC
```

Limitations: Transactions in Redis are limited by their optimistic nature and do not provide full ACID properties, particularly the ability to roll back due to logic errors.

Confidence: High — Basis: directly covered in retrieved docs
```

### redis-para-001: explain redis sorted sets and their use cases

```
Database: Redis  
Version: 8.0

Summary: Redis Sorted Sets (ZSets) are ordered collections of unique members with associated scores, allowing efficient range queries and rank operations.

Detailed Explanation: In Redis 8.0, a Sorted Set is similar to a regular set but each member has an associated floating-point score. Members are stored in order based on their scores, with ties broken lexicographically. This data structure is implemented using a skip list and hash table, providing O(log n) time complexity for insertions and O(log n + m) for range queries, where m is the number of elements returned.

Sorted Sets are particularly useful for applications that require ordered data, such as leaderboards, rate limiters, and priority queues. For example, in a leaderboard application, you can use Sorted Sets to store user scores with usernames as members and their scores as scores. This allows efficient retrieval of top scores or ranking users based on their scores.

Example:
```sql
ZADD leaderboard 100 "alice" 85 "bob"
ZINCRBY leaderboard 10 "bob"
ZRANGE leaderboard 0 -1 WITHSCORES        -- ascending by score
ZREVRANGE leaderboard 0 2                 -- top 3, descending
ZRANGEBYSCORE leaderboard 80 100
ZRANK leaderboard "bob"                   -- 0-based rank, ascending
```

Limitations: While Sorted Sets are efficient for ordered data, they do not support complex queries or aggregations. Any filtering or sorting must be handled at the application level when writing data to Redis.

Confidence: High | Basis: directly covered in retrieved docs
```


---

## Human review (2026-07-21 — v4, after adding Redis 8.0 to the knowledge base)

### Important methodology note before the numbers: the static prompt changed between v3 and v4

Between the v3 run and this run, `backend/llm/client.py`'s Rule 1 permanently
gained the multi-DB attribution clause (added while investigating the
ambiguous "how do transactions work" query, per your instruction in the
previous session). That is a real, intentional change to the static system
prompt — and at temperature 0, changing the static prefix changes the exact
token sequence for *every* request, so **all 45 shared v3/v4 entries came
back with different answer text**, including questions the new clause has no
direct bearing on (e.g. single-DB MySQL questions). This is expected
transformer behavior, not instability, and Section 8's "static prefix must
stay byte-identical" caching rule explains exactly why: I broke that
byte-identity on purpose for a correctness fix, so the old "0 changed
answers" regression-check method doesn't apply this round. Retrieval
(sources) were unaffected — 0 source changes across all 45 shared entries —
so I fell back to content-level checking (coverage stability + expanded
manual reads) instead of byte-diffing.

### Regression check on the 45 previously-established entries

Zero source changes, zero coverage regressions. Two entries improved
(`my-crud-001` 67%->100%, `my-innodb-001` 67%->100% by keyword) and one
stayed flat (`my-txn-001`, still 67%, same missing fact, still a scoring
artifact per the v3 finding). **Important correction to the automated
numbers: `my-innodb-001`'s coverage improvement is a false positive.**

### my-innodb-001 — the v3 Category A error is still present; the flag disappearing was a scoring artifact, not a fix

Read the v4 answer in full: it still states *"InnoDB does not support
full-text indexes natively; they are available through the MyISAM storage
engine"* — the exact same backwards, KB-contradicting claim from v3. It
scored 100% this time only because the regenerated answer happened to use
the word "default" in an unrelated code comment ("InnoDB as the default
storage engine"), satisfying the keyword check by coincidence. **This is
the clearest demonstration yet of why this project keeps a human in the eval
loop** — the automated flag list for this run (`pg-idx-002`, `my-txn-001`,
`redis-cmd-002`, `redis-para-001`) would have missed a known, previously-
identified fabrication entirely. Still not fixed (same reasoning as v3 —
retrieval-tuning candidate, not a same-turn patch): the FULLTEXT-bearing
chunk (`indexing#004`) still doesn't make top-4 for this question's
phrasing.

### Category B tracking — one of three no longer reproduces

- **pg-mvcc-001** and **pg-crud-002**: same underlying imprecision as v1-v3
  (Read-Committed-vs-snapshot over-generalization; the "9.1" RETURNING-
  version trivia, actually introduced in 8.2), just reworded by the
  regeneration. Confirmed still present, still minor/non-material, still
  tracked.
- **mg-txn-002**: the previously-tracked "transactions limited to a single
  database" fabrication **did not reproduce in v4** — the regenerated answer's
  Limitations section is now accurate and non-specific ("not suitable for all
  use cases," "performance overhead"). I'm not marking this "fixed" — nothing
  was deliberately changed about Mongo transaction handling, and this is
  exactly the token-sequence sensitivity described above, so the fabrication
  could resurface on the next prompt or KB change. Downgrading from "stable
  recurring error" to "not observed this run" until it either reappears or
  stays gone across another independent change.

### Redis cross-contamination — confirmed clean, including the deliberate TTL overlap test

Already verified via direct retrieval probes before this eval run (reported
separately): Redis TTL questions retrieve Redis-only, MongoDB TTL-index
questions retrieve Mongo-only, and a bare "what happens when a key expires"
surfaces exclusively Redis chunks in the top 6 — no MongoDB TTL-index
content ranks close enough to interfere, confirming the low-overlap
prediction. The eval set's permanent regression test for this,
**`redis-syn-001`** (Redis TTL vs MongoDB TTL index, both DBs named), scored
100% coverage and reads correctly: separate, accurately-labeled sections for
each database's mechanism (Redis `EXPIRE`/`SET...EX` vs Mongo
`createIndex(..., {expireAfterSeconds})`), no syntax blending. Rule 10 held
here too.

### redis-cmd-002 — confirmed scoring artifact, not a real gap

Flagged for missing the literal keyword `rollback`; the answer actually
says "does not support rolling back" and "ability to roll back" — correct
content, just a spacing/inflection mismatch against my own key_facts regex.
Read in full: MULTI/EXEC semantics, optimistic queuing, partial-application-
on-runtime-error behavior are all accurately described, matching
`commands-crud.md`.

### redis-para-001 — cache miss root-caused, not a cache bug

Investigated directly: the offline validation I did before adding this pair
used **batch encoding** (`encode([base, candidate])`, both texts together),
which gave 0.9920 similarity. The runtime cache path uses **single encoding**
(`encode([question])[0]`, one at a time, matching how `/ask` actually
embeds each incoming query) — under that exact code path, the real
similarity is **0.9154**, genuinely below the 0.92 threshold. Sentence-
transformers embeddings are not perfectly batch-invariant; this is a real,
if narrow, gap in my own validation method, not a defect in
`semantic_cache.py`. Content quality was unaffected — `redis-para-001` went
through a fresh (correct, 100%-coverage) generation instead of a cache hit,
so the *system* degraded gracefully; only the cache-hit test intent missed.
**Process fix applied going forward**: future paraphrase-pair validation
must use single-item `encode([text])` calls to match the runtime path
exactly, not batch encoding.

### New Redis content — spot-checked broadly, clean

Read all 12 new Redis entries in full (9 previously-unflagged + the 3 with
findings above). No new fabrications found: `EXPIRE`/`TTL`/`KEEPTTL`
mechanics, passive+active expiration, RDB `save` rule syntax and BGSAVE
fork-latency tradeoffs, AOF `appendfsync` durability tiers, `SCAN` vs `KEYS`
blocking behavior, `DEL` vs `UNLINK` sync/async distinction, Sorted Set
internals and use cases, and Hash `HSET`/`HGET` all check out accurately
against the source docs, including cross-DB contrast claims (next-key locks
vs PostgreSQL snapshot isolation, Redis's flat-hash vs MongoDB's nested
documents).

### Entry-level correctness

| | v3 (49 entries) | v4 (59 entries) |
|---|---|---|
| On-KB + paraphrase entries | 39 | 51 |
| 100% key-fact coverage (raw) | 35/39 | 48/51 |
| Material errors (human read) | 2 (mg-txn-002, my-innodb-001) | 1 (my-innodb-001 — mg-txn-002 not observed this run) |
| Scoring-artifact exclusions | 2 (my-txn-001, my-crud-001) | 2 (my-txn-001, redis-cmd-002) |
| **Raw fully-correct-and-complete** | **34/39 = 87.2%** | **48/51 = 94.1%*** |
| **Human-adjusted fully-correct** | **36/39 = 92.3%** | **50/51 = 98.0%*** |

\* Both v4 numbers benefit from `my-innodb-001` scoring 100% on keywords
despite still containing a confirmed material error, which the raw-count
methodology (100% facts AND no material error) is supposed to catch but the
automated flag list alone did not this round. Correcting for that
specifically: **raw 47/51 = 92.2%, adjusted 49/51 = 96.1%** — both still at
or above v3, so the headline finding holds (adding Redis did not degrade
overall correctness), but report the corrected figures, not the table's raw
ones, as the trustworthy numbers for this run.

The regression check on the pre-existing 39 Postgres/MySQL/Mongo entries is
clean: 0 source changes, 0 coverage regressions, and every content
difference traces to the identified prompt-prefix change rather than
retrieval or KB drift from adding Redis.
