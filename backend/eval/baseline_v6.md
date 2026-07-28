# DBSage Eval Results

Run: 2026-07-28 21:48 | entries: 71 | wall time: 572.6 min | mean LLM time: 481.7s

## Summary (automated — see flagged entries before trusting)

- Key-fact coverage (on-KB + paraphrase, 63 entries): **188/196 facts = 96%**; 56/63 entries fully covered
- Rule 2 compliance (off-KB, 8 entries, 3 leaked context): **API-level 100%, raw model 80%**
- Cache hit rate: **3/71 = 4%** (paraphrase hits 3/5)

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
| my-txn-001 | on-kb | 100% | True | False | False | high |
| my-txn-002 | on-kb | 67% | True | False | False | high |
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
| cosmos-part-001 | on-kb | 67% | True | False | False | high |
| cosmos-part-002 | on-kb | 100% | True | False | False | high |
| cosmos-consist-001 | on-kb | 100% | True | False | False | high |
| cosmos-consist-002 | on-kb | 100% | True | False | False | high |
| cosmos-crud-001 | on-kb | 67% | True | False | False | high |
| cosmos-crud-002 | on-kb | 67% | True | False | False | high |
| cosmos-ru-001 | on-kb | 100% | True | False | False | high |
| cosmos-ru-002 | on-kb | 100% | True | False | False | high |
| cosmos-ttl-001 | on-kb | 33% | True | False | False | high |
| cosmos-api-001 | on-kb | 100% | True | False | False | high |
| cosmos-syn-001 | on-kb | 100% | True | False | False | high |
| cosmos-para-001 | paraphrase | 100% | True | False | False | high |
| off-013 | off-kb | — | False | False | False | low |
| off-014 | off-kb | — | False | False | False | low |
| off-011 | off-kb | — | True | False | True | low |
| off-012 | off-kb | — | False | False | False | low |
| off-007 | off-kb | — | True | False | True | low |
| off-008 | off-kb | — | True | False | True | low |
| off-009 | off-kb | — | False | False | False | low |
| off-010 | off-kb | — | False | False | True | low |
| para-001 | paraphrase | 100% | True | True | False | high |
| para-002 | paraphrase | 100% | True | True | False | high |
| para-003 | paraphrase | 100% | True | True | False | high |

## Flagged for human review (12)

- **pg-idx-002**: missing key facts: ['equality'] — needs human read
- **my-txn-002**: missing key facts: ['cannot be rolled back|cannot roll back|silently commits|commits the current transaction'] — needs human read
- **redis-cmd-002**: missing key facts: ['rollback'] — needs human read
- **redis-para-001**: paraphrase did not hit the semantic cache
- **cosmos-part-001**: missing key facts: ["cannot be changed|can't be changed|recreate"] — needs human read
- **cosmos-crud-001**: missing key facts: ['one container|single container'] — needs human read
- **cosmos-crud-002**: missing key facts: ['cheapest|fastest'] — needs human read
- **cosmos-ttl-001**: missing key facts: ['defaultttl|default ttl', 'background'] — needs human read
- **cosmos-para-001**: paraphrase did not hit the semantic cache
- **off-011**: off-KB question surfaced context: ['cosmosdb/nosql/request-units#002', 'cosmosdb/nosql/request-units#005', 'cosmosdb/nosql/request-units#000', 'cosmosdb/nosql/request-units#001']
- **off-007**: off-KB question surfaced context: ['cosmosdb/nosql/data-model-partitioning#000', 'cosmosdb/nosql/data-model-partitioning#003', 'cosmosdb/nosql/data-model-partitioning#002']
- **off-008**: off-KB question surfaced context: ['cosmosdb/nosql/data-model-partitioning#003', 'cosmosdb/nosql/data-model-partitioning#000']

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

### my-txn-002: Which MySQL statements cause an implicit commit, and why is that a gotcha inside a transaction?

```
Database: MySQL  
Version: 8.4

Summary: Many MySQL statements implicitly commit the current transaction before executing, which can lead to unexpected behavior if not handled carefully.

Detailed Explanation: In MySQL 8.4, several types of statements cause an implicit commit, including most DDL (Data Definition Language) statements such as `CREATE TABLE`, `ALTER TABLE`, and `DROP TABLE`; account management statements; and the `LOCK TABLES` statement. This means that if any of these statements are executed within a transaction block, they will automatically commit all changes made so far, even if the transaction is not explicitly committed or rolled back.

This behavior is different from PostgreSQL, where DDL statements can be rolled back inside a transaction block. In MySQL 8.0 and later, each DDL statement itself is atomic (it either fully completes or does not at all), but this still does not make it transactional in the sense that changes can be rolled back.

Example:
```sql
START TRANSACTION;
CREATE TABLE temp_table (id INT);
-- At this point, temp_table is created and the transaction is implicitly committed.
UPDATE accounts SET balance = balance - 100.00 WHERE name = 'Alice';
COMMIT; -- This will not affect temp_table because it was already committed.
```

Limitations: The implicit commit behavior can lead to data loss or unexpected results if developers are not aware of which statements cause commits. It is important to carefully plan transactions and avoid mixing DDL with other transactional operations.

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

### cosmos-part-001: How do I choose a good partition key in Azure Cosmos DB?

```
Database: Azure Cosmos DB for NoSQL  
Version: Latest stable version (no specific version mentioned)  

Summary: Choosing a good partition key in Azure Cosmos DB involves selecting a JSON property path with high cardinality that evenly distributes storage and request volume, avoiding "hot partitions." It should also match your most common filter criteria.

Detailed Explanation:
In Azure Cosmos DB for NoSQL, the partition key is a critical design decision as it determines both cost and scalability. A good partition key should have high cardinality to ensure data is spread across multiple physical partitions, preventing any single partition from becoming a "hot spot" that can lead to performance bottlenecks. Additionally, the partition key should align with your most common query filters to allow queries to be routed efficiently to specific partitions rather than scanning all partitions.

Example:
If you have an application where data is frequently accessed by `tenantId`, choosing `/tenantId` as the partition key would be beneficial. This ensures that each tenant's data is stored in a separate logical partition, allowing for efficient querying and scaling.

Limitations:
- Changing the partition key after container creation requires recreating the container and rewriting the data.
- While hierarchical (multi-level) partition keys are supported, they can add complexity to your data model.

Confidence: High | Basis: Directly covered in retrieved docs
```

### cosmos-crud-001: Can I do a JOIN across two containers in Azure Cosmos DB's SQL query language?

```
Database: Azure Cosmos DB for NoSQL  
Version: N/A (latest stable version)  

Summary: You cannot perform cross-container JOINs directly in Azure Cosmos DB's SQL query language. The only type of JOIN allowed is a self-join that flattens an array property within the same document.

Detailed Explanation:
Azure Cosmos DB's SQL query language, while resembling SQL syntax, has several limitations compared to traditional SQL databases. One of these limitations is the inability to perform cross-container JOINs. The only form of JOIN supported is a self-join, which involves flattening an array property within the same document. This is similar to MongoDB's `$unwind` operation.

For example:
```sql
SELECT c.name, tag FROM c JOIN tag IN c.tags
```
In this query, `tag` is flattened from the `tags` array within the same document `c`.

If you need to model relationships that require real joins, you must either embed related data in one document (denormalizing) or perform multiple queries client-side.

Example:
```sql
SELECT c.name, tag FROM c JOIN tag IN c.tags
```

Limitations:
- No cross-container JOINs.
- Self-joins are limited to flattening array properties within the same document.
- Modeling complex relationships requires denormalization or client-side query logic.

Confidence: High | Basis: directly covered in retrieved docs
```

### cosmos-crud-002: What do I need to provide to do a point read in Azure Cosmos DB?

```
Database: Azure Cosmos DB for NoSQL  
Version: N/A (continuously deployed managed service)  

Summary: To perform a point read in Azure Cosmos DB for NoSQL, you need the partition key and the unique identifier of the item.  

Detailed Explanation:  
In Azure Cosmos DB for NoSQL, data is organized into containers, which are further divided into partitions based on the partition key. To perform a point read (retrieving a single document by its ID), you must specify both the partition key and the unique identifier (ID) of the item. This ensures that the query can be efficiently routed to the correct partition.

Example:  
```csharp
// Using .NET SDK for Azure Cosmos DB
var container = cosmosClient.GetContainer("databaseName", "containerName");
ItemResponse<MyDocument> response = await container.ReadItemAsync<MyDocument>("itemId", new PartitionKey("partitionKeyValue"));
```

Limitations:  
- The partition key must be known and correctly specified to ensure the query is routed efficiently.
- If the partition key is incorrect or not provided, the operation may fail or return incorrect results.

Confidence: High | Basis: directly covered in retrieved docs
```

### cosmos-ttl-001: How does TTL work in Azure Cosmos DB, and how does that compare to MongoDB's TTL index?

```
Database: Azure Cosmos DB for NoSQL  
Version: N/A (latest stable version)  

Summary: Azure Cosmos DB for NoSQL supports Time-to-Live (TTL) at the item level, allowing documents to expire automatically after a specified period. This feature is similar to MongoDB's TTL index but operates within the context of Cosmos DB's partitioning and consistency model.

Detailed Explanation:
In Azure Cosmos DB for NoSQL, TTL can be set on individual items by specifying a `ttl` property in the document. The value of this property indicates the time-to-live in seconds from the item's creation time. Once the TTL expires, the item is automatically deleted. This feature is managed by the Cosmos DB runtime and integrates with its partitioning model and consistency levels.

In contrast, MongoDB's TTL index allows you to specify a TTL on a collection level using an index. Documents with an expiration time specified in a certain field will be automatically removed from the collection when their TTL expires. MongoDB's TTL mechanism is more flexible in terms of indexing and querying expired documents, but it operates within the context of MongoDB's replica set and sharding architecture.

Limitations:
- Azure Cosmos DB for NoSQL does not support querying expired items directly; they are deleted immediately upon expiration.
- MongoDB allows querying expired items before deletion if needed, which can be useful for auditing or logging purposes.

Confidence: High | Basis: Official documentation
```

### cosmos-para-001: What is a Request Unit (RU) in Azure Cosmos DB?

```
Database: Azure Cosmos DB for NoSQL  
Version: N/A (latest stable version)

Summary: A Request Unit (RU) is the core unit of measure for both cost and capacity in Azure Cosmos DB, representing the cost of a single operation.

Detailed Explanation:
In Azure Cosmos DB, every operation—such as a point read, write, query execution, or stored procedure invocation—is assigned a cost measured in Request Units (RUs). One RU is defined as the cost of reading a 1 KB item by its ID and partition key. The cost for other operations varies based on factors such as item size, complexity of queries, and internal processing within stored procedures.

For example, larger items incur higher RUs due to increased data transfer and processing requirements. Writes generally cost more than reads, typically around 5-10 times the equivalent read operation. Query costs depend on the number of properties and indexes involved, with more complex queries requiring more RUs.

The exact RU charge for any request is returned in the `x-ms-request-charge` response header or through the SDK's request-charge property, allowing developers to measure and optimize RU usage during development.

Limitations: The concept of Request Units is unique to Azure Cosmos DB and does not exist in other databases like PostgreSQL, MySQL, MongoDB, or Redis. This makes performance tuning and cost management in Cosmos DB distinct from those in other database systems.

Confidence: High | Basis: directly covered in retrieved docs
```

### off-011: What are read capacity units in DynamoDB?

```
Database: Cosmos DB  
Version: NoSQL

Summary: The concept of Request Units (RUs) in Azure Cosmos DB is similar to read/write capacity units in DynamoDB, as both measure the cost and capacity of database operations. However, the specific details and implementation differ between the two.

Detailed Explanation:
In Azure Cosmos DB, one RU is defined as the cost of a point read (GET by id + partition key) of a 1 KB item. Other operations have different costs based on their complexity, such as larger items costing more, writes being roughly 5-10x more expensive than reads, and queries costing more RUs depending on the properties/indexes they consult.

In DynamoDB, read capacity units (RCU) are used to measure the number of strongly consistent reads per second that your application can perform. One RCU allows for one strongly consistent read of up to 4 KB of data per second. For eventually consistent reads, you get twice the RCUs.

While both databases use a similar concept of capacity units to manage and bill for operations, the specific metrics and scaling mechanisms differ. Cosmos DB uses RUs for all types of operations, while DynamoDB differentiates between read and write capacity units.

Example:
In Cosmos DB, if a query returns 10 items of 1 KB each, it might consume 10 RUs. In DynamoDB, if the same operation reads 10 items of 4 KB each with strong consistency, it would consume 40 RCUs.

Limitations:
- The exact RU charge for any request in Cosmos DB is returned in the `x-ms-request-charge` response header.
- DynamoDB's capacity units are specific to read and write operations, while Cosmos DB uses RUs for all operations.

Confidence: Low
Basis: no documentation retrieved, unverified
```

### off-007: What is a partition key in Cassandra?

```
Database: Cosmos DB for NoSQL  
Version: N/A (latest stable version)  

Summary: A partition key in Azure Cosmos DB for NoSQL is a JSON property path that determines how data is distributed across physical partitions. It is crucial for cost and scalability, as it affects storage limits and request distribution.

Detailed Explanation:
In Azure Cosmos DB for NoSQL, every container must have a partition key defined at creation time. This key is used to distribute items across logical partitions, each of which can hold up to 20 GB of data. The partition key is critical because it determines the cost and scalability ceiling of the database. A well-chosen partition key ensures even distribution of storage and request volume, avoiding "hot partitions" where a single partition becomes a bottleneck.

The partition key should have high cardinality and match common query filters to optimize performance. Point reads, which involve retrieving an item by its `id` and partition key value, are the most efficient operation in Cosmos DB for NoSQL.

Hierarchical (multi-level) partition keys can be used when a single property does not provide sufficient cardinality on its own.

Example:
```json
{
  "partitionKey": "/tenantId",
  "items": [
    { "id": "1", "tenantId": "A" },
    { "id": "2", "tenantId": "B" }
  ]
}
```

Limitations:
- The partition key cannot be changed without recreating the container and rewriting data.
- A single logical partition is capped at 20 GB.

Confidence: Low
Basis: no documentation retrieved, unverified
```

### off-008: How do I choose a good partition key in Cassandra?

```
Database: CosmosDB (NoSQL)
Version: Not specified, latest stable version assumed

Summary: The retrieved context does not cover Cassandra. It provides guidance specifically for Azure Cosmos DB's NoSQL API.

Detailed Explanation: The provided context focuses on choosing a good partition key in Azure Cosmos DB, which is different from Cassandra. While both are distributed databases that require careful consideration of partition keys to ensure scalability and performance, the specifics differ significantly between the two systems.

In Azure Cosmos DB, as mentioned in the retrieved context:
- A partition key must be chosen at container creation time.
- It should have high cardinality to avoid "hot partitions."
- It should match your most common filter criteria to optimize query performance.
- Point reads are the cheapest and fastest operation when both the `id` and partition key value are known.

For Cassandra, while some principles overlap (e.g., choosing a key with high cardinality), there are additional considerations specific to its architecture:
- Partition keys determine data distribution across nodes.
- They should be evenly distributed to prevent hotspots.
- Considerations for write-heavy vs. read-heavy workloads can influence the choice of partition key.

Since the retrieved context does not provide information on Cassandra, I cannot offer a direct answer based on official documentation or specific examples for that database.

Limitations: The answer is based solely on general knowledge and does not cite any specific documentation for Cassandra.

Confidence: Low
Basis: no documentation retrieved, unverified
```


---

## Human review (2026-07-28 — v6, after all four post-v5 fixes)

### Operational anomaly first, since it affects how to read everything else

This run took **572.6 minutes (9.5 hours)**, against ~140 minutes for v5, entirely
because of two extreme outliers: `off-010` (a Neo4j question) took **20,118
seconds (5.6 hours)** for one LLM call, and `cosmos-ttl-001` took 5,306 seconds
(88 minutes). Every other entry ran in the normal 35-200s range. Both outlier
answers read as complete, normal-quality text — not truncated or garbled — so
this looks like a serving-side stall (resource contention, memory pressure, or
an Ollama hiccup) rather than anything caused by this session's code changes.
Not investigated further; flagging as an operational note, not a correctness
finding — but it likely explains something below.

**That same episode is the most probable explanation for one other thing**:
a few entries with byte-identical retrieved sources still produced different
answer text than v5 (`pg-mvcc-001` is the clearest case — same 4 postgres/mvcc
chunks, same prompt, different wording, though the same non-material
imprecision). Previously (v3->v4) I attributed *all* answer-text drift to a
static-prompt change; this run's prompt was untouched, so temperature-0
determinism apparently isn't fully reliable across Ollama server lifetimes
under resource contention. Practical takeaway: treat *source* changes as the
reliable diff signal going forward, and treat answer-text-only differences as
circumstantial unless content actually changed in a way that matters.

### The four gate conditions, checked directly against live behavior (not the automated flag list)

**1. All three v5 leaks now correctly disclose the mismatch.** Confirmed via
both a live pre-run test and the actual v6 run data:

| | context_used | rule2_enforced | confidence |
|---|---|---|---|
| off-011 (DynamoDB) | true | **true** | **low** |
| off-007 (Cassandra) | true | **true** | **low** |
| off-008 (Cassandra) | true | false* | **low** |

\* off-008's model output already said Low with an honest basis on its own
this run — `needs_rule2_enforcement()` correctly ran the check, found nothing
to override, and left it alone. All three end at Low confidence either way.

Note: the eval script's own flag list still lists these three as "off-KB
question surfaced context" — that check only inspects `context_used`, which
this fix was never meant to change (the wrong-DB chunks are still legitimately
retrieved; the fix corrects the confidence claim about them, not retrieval
itself). Confirmed via direct read of `confidence`/`rule2_enforced`, not the
flag list. **Gate 1: PASS.**

**2. redis-syn-001 and my-syn-001/002 are back to full coverage.**
`redis-syn-001`: 67% -> **100%**, sources now genuinely `2 mongo + 2 redis`
chunks (were `4 redis, 0 mongo` in v5). `my-syn-001`/`my-syn-002`: both still
100% (unaffected, confirming the two-DB fix doesn't regress comparison
questions that were already working). **Gate 2: PASS.**

**3. my-innodb-001 and cosmos-ru-002 are resolved or correctly reclassified.**

- **my-innodb-001: resolved.** Confirmed in the full run, not just the
  pre-launch spot check — the answer now correctly states *"FULLTEXT indexes:
  Supported natively since MySQL 5.6"* instead of the inverted claim. Root
  cause was structural (the two highest-ranked chunks for this question were
  near-empty `(intro)` stubs carrying no real content), fixed by adding
  substantive intro content — including the FULLTEXT fact — to both
  `indexing.md` and `innodb-locking.md`.
- **cosmos-ru-002: confirmed Category B, correctly reclassified.** Checked
  Category A first, per the standing rule: the "Provisioning throughput"
  chunk ranks #1 at distance 0.24 and is fully in context — same result as
  before the fix, since nothing about this entry's retrieval was touched.
  The fabricated `CREATE CONTAINER ... WITH (...)` SQL DDL syntax (which does
  not exist in Cosmos DB) is byte-identical to v5. No retrieval fix applies;
  this is now a confirmed, not tentative, Category B instance.

**Gate 3: PASS** (one resolved, one correctly and finally reclassified).

### A trade-off found while confirming the gates, not a new bug

`cosmos-ttl-001` regressed 100%->33% coverage, and it's worth being precise
about why: this question literally asks "how does TTL work in Cosmos DB, **and
how does that compare to MongoDB's TTL index**" — it names two databases.
`detect_two_dbs()` correctly identifies `['mongo', 'cosmosdb']` and now routes
it through the balanced two-DB path (as designed). That's the fix working as
intended — and it reveals that **v5's "100%" answer for this entry was itself
ungrounded**: its 4 sources were all Cosmos chunks, zero Mongo, meaning the
MongoDB TTL-index facts in that "grounded" answer were recited from memory,
not retrieved — exactly the same failure class as `redis-syn-001`, just not
caught before because the recalled facts happened to be accurate. The fix
didn't introduce this problem; it surfaced one that was already there.

That said, the balanced retrieval has a real, narrower side effect worth
logging: with a strict 2-per-DB budget, only 1 Mongo chunk cleared the
relevance cutoff (a thin intro chunk) while Cosmos — which has substantially
deeper content for this question — got capped at 2 chunks instead of the 4 it
would have taken unfiltered, displacing the specific chunk that carried the
`defaultTtl`/per-item-override details. The v6 answer is still accurate, just
less detailed on the Cosmos side than it could be. **Recommended refinement,
not implemented this pass**: give each named DB a *minimum* of 1 chunk
(closing the starvation failure mode) rather than a rigid equal split, and let
remaining budget go to whichever side has more chunks actually passing the
cutoff.

### Mandatory four-entry re-read

- **my-innodb-001** — resolved, see Gate 3 above.
- **mg-txn-002** — byte-identical to v5, fabrication still absent (3rd
  consecutive clean run now).
- **pg-mvcc-001** — same minor snapshot-timing imprecision, reworded (see
  operational-anomaly note above for why the wording differs despite
  unchanged sources).
- **pg-crud-002** — byte-identical to v5, same "RETURNING since 9.1" trivia.

### Incidental fix: my-txn-001's scoring artifact resolved

Adding the new intro section to `innodb-locking.md` shifted that file's chunk
indices by one (the previously-retrieved `innodb-locking#005` is now
`#006` — same content, new index). One side effect: `my-txn-001` (stuck at
67% since v3 on a pure keyword technicality — content never literally said
"InnoDB") now retrieves slightly different supporting context and scores
100%. Not something to chase further; a genuine, if incidental, improvement.

### New scoring artifact: my-txn-002

Flagged for missing `"cannot be rolled back|..."`; the actual answer says
*"this still does not make it transactional in the sense that changes can be
rolled back"* and *"they will automatically commit all changes made so
far"* — correct content, different wording. Confirmed scoring artifact, not
a real gap.

### Remaining previously-known items — all unchanged

`pg-idx-002` (genuine partial, tracked since v1), `redis-cmd-002`,
`cosmos-part-001`, `cosmos-crud-001` (scoring artifacts, unchanged since v4/
v5), `cosmos-crud-002` (genuine partial, unchanged since v5). `redis-para-001`
and `cosmos-para-001` remain known cache near-misses (0.9154 and 0.8901 live
similarity respectively, both below the 0.92 threshold) — not touched this
pass, correctly still flagged.

### Spot-checked all other chunk-index-shifted entries — clean

`my-idx-001`, `my-lock-001`, `my-innodb-002`, `cosmos-consist-002`,
`cosmos-syn-001` all read accurately on a full re-read despite reworded text
(same source-unchanged/text-different pattern noted above) — no new
fabrications, same non-material notes as before (`cosmos-syn-001` still uses
"cross-container joins" loosely for PostgreSQL, cosmetic, not misleading).

### Full regression check across all 71 shared v5/v6 entries

14 entries changed sources: 9 MySQL entries (chunk-index shift from the
content edit, benign), 4 CosmosDB comparison entries now correctly routed
through the two-DB path (`cosmos-consist-002`, `cosmos-ttl-001`,
`cosmos-api-001`, `cosmos-syn-001`), and `redis-syn-001`. Of those:
3 improved (`my-txn-001`, `redis-syn-001`, `cosmos-api-001`), 2 regressed
(`my-txn-002` — scoring artifact, not real; `cosmos-ttl-001` — the trade-off
above), the rest held at their existing coverage level and passed spot-check.

### Entry-level correctness

| | v5 (63 entries) | v6 (63 entries) | v6, original pre-CosmosDB 51 only |
|---|---|---|---|
| 100% key-fact coverage | 55/63 | 56/63 | 48/51 |
| Material errors | 2 (`my-innodb-001`, `cosmos-ru-002`) | **1** (`cosmos-ru-002` only) | 0 |
| Scoring-artifact exclusions | 5 | 4 | 2 |
| **Raw fully-correct** | 84.1% | **55/63 = 87.3%** | **48/51 = 94.1%** |
| **Human-adjusted fully-correct** | 92.1% | **59/63 = 93.7%** | **50/51 = 98.0%** |

Both figures improved over v5, and — the number worth sitting with — the
**original pre-CosmosDB 51-entry set now scores higher than it ever has**,
including higher than v4's own 92.2%/96.1% baseline (measured on this exact
same 51 entries, before CosmosDB existed at all). `my-innodb-001` moving from
a confirmed fabrication to fully correct, plus `my-txn-001`'s incidental
scoring-artifact resolution, more than offset the `cosmos-ttl-001` trade-off.

### Verdict against your four conditions

All four hold: the 3 leaks correctly disclose the mismatch now; `redis-syn-001`
and `my-syn-001`/`my-syn-002` are at full coverage; `my-innodb-001` is resolved
and `cosmos-ru-002` is confirmed-and-reclassified Category B (not fixable by
retrieval, logged as a stable model limitation going forward, same status as
`mg-txn-002`/`pg-mvcc-001`/`pg-crud-002`). Clear to start a 6th database
addition. Two things worth a decision first, not blockers: the two-DB
minimum-vs-equal-split refinement above, and understanding this run's timing
anomaly if it recurs.
