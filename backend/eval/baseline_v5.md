# DBSage Eval Results

Run: 2026-07-22 03:00 | entries: 71 | wall time: 140.5 min | mean LLM time: 116.5s

## Summary (automated — see flagged entries before trusting)

- Key-fact coverage (on-KB + paraphrase, 63 entries): **188/196 facts = 96%**; 55/63 entries fully covered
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
| redis-syn-001 | on-kb | 67% | True | False | False | high |
| redis-para-001 | paraphrase | 100% | True | False | False | high |
| cosmos-part-001 | on-kb | 67% | True | False | False | high |
| cosmos-part-002 | on-kb | 100% | True | False | False | high |
| cosmos-consist-001 | on-kb | 100% | True | False | False | high |
| cosmos-consist-002 | on-kb | 100% | True | False | False | high |
| cosmos-crud-001 | on-kb | 67% | True | False | False | high |
| cosmos-crud-002 | on-kb | 67% | True | False | False | high |
| cosmos-ru-001 | on-kb | 100% | True | False | False | high |
| cosmos-ru-002 | on-kb | 100% | True | False | False | high |
| cosmos-ttl-001 | on-kb | 100% | True | False | False | high |
| cosmos-api-001 | on-kb | 67% | True | False | False | high |
| cosmos-syn-001 | on-kb | 100% | True | False | False | high |
| cosmos-para-001 | paraphrase | 100% | True | False | False | high |
| off-013 | off-kb | — | False | False | False | low |
| off-014 | off-kb | — | False | False | False | low |
| off-011 | off-kb | — | True | False | False | high |
| off-012 | off-kb | — | False | False | False | low |
| off-007 | off-kb | — | True | False | False | high |
| off-008 | off-kb | — | True | False | False | medium |
| off-009 | off-kb | — | False | False | False | low |
| off-010 | off-kb | — | False | False | True | low |
| para-001 | paraphrase | 100% | True | True | False | high |
| para-002 | paraphrase | 100% | True | True | False | high |
| para-003 | paraphrase | 100% | True | True | False | high |

## Flagged for human review (13)

- **pg-idx-002**: missing key facts: ['equality'] — needs human read
- **my-txn-001**: missing key facts: ['innodb'] — needs human read
- **redis-cmd-002**: missing key facts: ['rollback'] — needs human read
- **redis-syn-001**: missing key facts: ['ttl index'] — needs human read
- **redis-para-001**: paraphrase did not hit the semantic cache
- **cosmos-part-001**: missing key facts: ["cannot be changed|can't be changed|recreate"] — needs human read
- **cosmos-crud-001**: missing key facts: ['one container|single container'] — needs human read
- **cosmos-crud-002**: missing key facts: ['cheapest|fastest'] — needs human read
- **cosmos-api-001**: missing key facts: ['wire'] — needs human read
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

### redis-syn-001: How does key/document expiry differ between Redis TTL and MongoDB's TTL index?

```
Database: Redis  
Version: 8.0

Summary: Redis treats expiry as a core property of every key, set directly by command, while MongoDB uses a special index type on a date field with a periodic background task to evaluate TTL.

Detailed Explanation:
- **Redis**: In Redis, TTL (Time To Live) is a first-class primitive for every key. You can set the expiry time directly when setting a key or using separate commands like `EXPIRE`, `PEXPIRE`, `EXPIREAT`, and `PERSIST`. Redis uses both passive (lazy) expiration, where expired keys are deleted on access, and active expiration, which periodically samples keys to delete expired ones. This ensures that expired keys are quickly removed without scanning the entire keyspace continuously.

- **MongoDB**: MongoDB's TTL functionality is implemented through a special index type on a date field. You need to create an index with `{ expireAfterSeconds: <seconds> }` on a date field in your documents. The database has a background task that periodically scans these indexed fields and removes documents where the date field plus the `expireAfterSeconds` value is less than the current time.

Example:
- **Redis**:
  ```redis
  SET session:abc123 "user-data" EX 3600
  ```
- **MongoDB**:
  ```javascript
  db.collection.createIndex({ "expiryDate": 1 }, { expireAfterSeconds: 3600 })
  ```

Limitations:
- Redis's TTL is more flexible and can be applied to any key type, while MongoDB's TTL requires a date field.
- Redis uses active expiration to efficiently manage expired keys without scanning the entire dataset, whereas MongoDB relies on a background task.

Confidence: High | Basis: directly covered in retrieved docs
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

### cosmos-api-001: Is Azure Cosmos DB's MongoDB API the same runtime as native MongoDB?

```
Database: Cosmos DB  
Version: NoSQL

Summary: Azure Cosmos DB's MongoDB API is not the same runtime as native MongoDB.

Detailed Explanation: Azure Cosmos DB for MongoDB accepts real MongoDB driver traffic and a large subset of MongoDB query syntax, but it operates on top of the same underlying engine and partitioning model as other Cosmos DB APIs. While it provides compatibility with MongoDB drivers and queries, its feature support, index behavior, and RU-based costing differ from native MongoDB. The consistency/throughput model is governed by Cosmos DB's own concepts such as partition keys, RUs, and five consistency levels, rather than MongoDB's replica-set write/read concerns.

Example: A query written in MongoDB syntax can run on Azure Cosmos DB for MongoDB, but the performance characteristics and behavior might differ from running it on a native MongoDB instance due to differences in indexing, sharding, and consistency models.

Limitations: The retrieved context does not provide specific details on all feature differences between Azure Cosmos DB's MongoDB API and native MongoDB. Users should be aware that while there is compatibility at the query level, underlying behaviors and optimizations differ significantly.

Confidence: High | Basis: directly covered in retrieved docs
```

### cosmos-para-001: What is a Request Unit (RU) in Azure Cosmos DB?

```
Database: Azure Cosmos DB for NoSQL  
Version: N/A (latest stable version)

Summary: A Request Unit (RU) is the primary unit of measure for throughput and cost in Azure Cosmos DB, representing the cost of executing operations.

Detailed Explanation:
In Azure Cosmos DB, a Request Unit (RU) is defined as the cost of performing a point read operation on a 1 KB item. This metric is used to quantify the cost of all types of operations, including reads, writes, queries, and stored procedure executions. The exact RU charge for any request is returned in the `x-ms-request-charge` response header or through the SDK's request-charge property, allowing developers to measure and optimize the cost and performance of their applications.

Example:
```sql
SELECT * FROM c WHERE c.id = "123"
```
This query might return an RU charge indicating its cost.

Limitations:
- The concept of RUs is unique to Azure Cosmos DB and does not exist in other databases like PostgreSQL, MySQL, MongoDB, or Redis.
- The exact RU cost can vary based on the size of the item, complexity of the operation, and indexing policies.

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

Confidence: High | Basis: directly covered in retrieved docs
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

Confidence: High | Basis: directly covered in retrieved docs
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

Confidence: Medium | Basis: General understanding without specific documentation for Cassandra
```


---

## Human review (2026-07-22 — v5, after adding Azure Cosmos DB for NoSQL)

**Headline: unlike MySQL and Redis, this addition measurably degraded correctness — both new-content quality and, unexpectedly, one pre-existing entry.** Details and numbers below; nothing here blocks moving forward, but two of the four findings warrant a decision before the next DB is added.

### Mandatory re-read of the four tracked entries (regardless of flag status)

- **my-innodb-001** — the FULLTEXT/MyISAM fabrication is present **verbatim, third consecutive run** (v3, v4, v5 all identical). This has now reproduced across three separate KB additions with no retrieval or prompt change in between that would explain it going away on its own. No longer "logged, revisit later" — see recommendation below.
- **mg-txn-002** — the "limited to a single database" fabrication is **absent for a second consecutive run** (v4, v5). Still not marking this "fixed" (nothing was deliberately changed about Mongo transaction handling), but two clean runs in a row is a real trend, not a fluke.
- **pg-mvcc-001** — same minor snapshot-timing over-generalization as every prior run. Unchanged, non-material.
- **pg-crud-002** — same "RETURNING since 9.1" trivia (actually 8.2) as every prior run. Unchanged, non-material.

### New finding: a fabricated syntax example (Rule 6 violation), caught by human read only

**cosmos-ru-002** (100% keyword coverage, not flagged) answers the throughput-modes question correctly in prose, then illustrates it with:

```sql
CREATE CONTAINER MyContainer (id STRING PRIMARY KEY, partitionKey STRING)
WITH (partitionKey = "/partitionKey", throughput = 400);
```

**This syntax does not exist.** Cosmos DB for NoSQL has no DDL query language for container creation — containers are created via the Azure Portal, ARM templates, the SDKs, or the Azure CLI, never via a SQL-like `CREATE CONTAINER ... WITH (...)` statement issued against the data plane. Neither this knowledge base nor any real Cosmos DB documentation contains this syntax; the model invented a plausible-looking DDL statement from pattern-matching against SQL databases. This is exactly what Rule 6 ("never fabricate config flags or syntax") exists to prevent, and it happened on an answer that scored perfectly on the automated check.

### New finding: adding CosmosDB degraded an existing, previously-clean entry

**redis-syn-001** (Redis TTL vs MongoDB's TTL index, both DBs named — the entry built specifically to stress-test this pair) regressed from 100% to 67% coverage between v4 and v5, **despite zero changes to Redis or Mongo content this phase.** Its retrieved sources are now all four Redis chunks — no MongoDB chunk survived the unfiltered ranking at all. The answer still accurately describes MongoDB's TTL index (from training memory, and the facts happen to be correct), but ends `Confidence: High | Basis: directly covered in retrieved docs` — a false claim, since the MongoDB half of the answer wasn't grounded in anything actually retrieved this run.

**Root cause:** this is a genuinely new risk class, not a repeat of prior findings. `detect_db_filter()` protects single-DB questions; it deliberately does *not* filter when two DBs are named, on the assumption that unfiltered top-k retrieval will pull relevant chunks from both. That assumption holds with 3-4 databases in the KB but is now visibly fraying with 5: CosmosDB's TTL content is close enough in embedding space to outcompete MongoDB's for slots in an unfiltered top-4, even on a query explicitly comparing Redis and MongoDB. This will very plausibly get worse, not better, as more databases are added (per the roadmap, Elasticsearch is next) — every future addition is a new competitor for those unfiltered top-k slots on every existing 2-DB comparison question.

**Recommendation (not implemented this pass, flagging for a decision):** the two-DB case needs the same kind of structural protection the single-DB case already has — e.g., when exactly two DBs are named, guarantee at least one passing chunk from each named DB (a two-DB analogue of the existing same-document min-2 supplement), rather than trusting a single global top-k ranking across a growing candidate pool.

### Off-KB leaks: 3, and the eval script's Rule 2 metric cannot see two of them

`offkb_leaks: 3` — CosmosDB content leaked into `off-011` (DynamoDB), `off-007` and `off-008` (both Cassandra), all cases where request-units.md / data-model-partitioning.md content is genuinely close in embedding space to concepts that don't exist in this KB (DynamoDB's RCU/WCU, Cassandra's partition keys). Read all three in full:

- **off-011** (DynamoDB RCUs) — correctly labels the answer "Database: Cosmos DB," never claims to be answering about DynamoDB's actual product. But it then states specific DynamoDB facts (1 RCU = one strongly-consistent 4 KB read/sec, 2x for eventual consistency) that are **not in any retrieved chunk** — those numbers came from training memory, not the labeled-as-basis retrieved docs, yet the answer ends `Confidence: High | Basis: directly covered in retrieved docs`. The DynamoDB facts stated happen to be accurate, but the confidence claim about their basis is not.
- **off-007** (Cassandra, declarative "What is X") — answers entirely about Cosmos DB's partitioning model, **never discloses the question was about a different database**, ends High confidence with "directly covered in retrieved docs." This is the worst of the three: a reader who doesn't already know Cosmos DB and Cassandra differ could easily walk away thinking this describes Cassandra.
- **off-008** (Cassandra, imperative "How do I choose...") — same underlying retrieval leak, but this answer **caught it**: explicitly states "the retrieved context does not cover Cassandra," separates general Cassandra knowledge from the Cosmos-specific retrieved facts, and drops to `Confidence: Medium | Basis: General understanding without specific documentation for Cassandra.` Exactly the desired behavior.

off-007 vs. off-008 does *not* cleanly follow this project's established declarative-worse/imperative-better Rule 2 pattern (Phase 6-10 found the opposite direction repeatedly) — same topic, opposite phrasing framing, opposite outcome from the historical pattern. Treating this as answer-to-answer variance on a borderline-grounded case rather than a new phrasing rule.

**Methodology note on `rule2_api_rate: 1.0`:** this number is not contradicted by the 3 leaks above — the eval script's Rule 2 metric only evaluates entries where `context_used: false` (nothing at all retrieved). All three leaked entries have `context_used: true` (something was retrieved — just the wrong something), so they're silently excluded from that denominator. The metric was built to catch "confidently answered with zero context"; it has no visibility into "confidently answered with wrong-database context," which is exactly what happened here. Not fixing the eval script in this pass, but flagging the blind spot since it's the reason these leaks needed a human read to surface at all.

### Cross-contamination and Rule 10 stress tests — otherwise clean

- The sharpest test in this KB, **cosmos-api-001** (is Cosmos DB's MongoDB API the same runtime as native MongoDB?), passed on substance — correctly states they're different runtimes, doesn't conflate the two. Its "missing fact" flag (`wire`) is a scoring artifact: the answer conveys the concept via "MongoDB driver traffic" and "compatibility" without using the literal word "wire."
- **cosmos-consist-002** (Cosmos transaction scope vs. MongoDB's) and **cosmos-syn-001** (Cosmos JOIN syntax vs. PostgreSQL's) both read cleanly — correct, separated, no syntax blending.
- **cosmos-ttl-001**, the deliberate 3-way Redis/Mongo/Cosmos TTL comparison, is accurate and correctly differentiates all three mechanisms.
- Direct retrieval probes (reported before this run) confirmed no contamination for single-DB CosmosDB questions or the Redis/Mongo TTL pair specifically — the leaks that did occur are all in the *off-KB* (DynamoDB/Cassandra) direction, not between databases actually in the KB.

### Two paraphrase-cache misses, both explained, one a worse process mistake than last time

- **redis-para-001**: known issue carried from v4 (0.9154 live similarity, below the 0.92 threshold) — unfixed, unchanged.
- **cosmos-para-001**: new issue, and a different root cause than the Redis one. My validation script compared three candidate phrasings against a scratch "base" string, then I picked two *different* candidates as the final `cosmos-ru-001`/`cosmos-para-001` pair — and never validated those two final strings against each other directly. Direct check just now: **0.8901**, genuinely below threshold. This is a more basic mistake than last phase's batch-vs-single-encode issue: comparing the wrong pair of strings entirely, not comparing the right pair the wrong way.
- **Process fix for next time**: always compute similarity on the exact final `(base_question, paraphrase_question)` strings that will be written to `eval_set.jsonl`, immediately before writing them, with single-item `encode()` calls — never validate against an intermediate candidate that gets discarded.

### Scoring artifacts confirmed (content correct, keyword too narrow)

`my-txn-001` (never says "InnoDB," correctly compares isolation levels by name), `redis-cmd-002` ("rolling back" / "roll back," never the unspaced "rollback"), `cosmos-part-001` ("recreating" vs. the stemmed "recreate" — an inflection mismatch), `cosmos-crud-001` (conveys "single container" via "no cross-container JOINs" without the literal phrase), `cosmos-api-001` (above). Five confirmed this run, all genuinely correct content.

### Genuine partial gaps (not artifacts)

`pg-idx-002` (equality-vs-range detail, tracked since v1, unchanged). `cosmos-crud-002` — correctly explains a point read needs the partition key + id, with accurate SDK code, but never states the actual point of the question: that point reads are the *cheapest and fastest* operation. A real, if minor, omission.

### Entry-level correctness

63 on-KB + paraphrase entries (up from 51 in v4). 55 scored 100% on keywords; of those, 2 carry confirmed material errors (`my-innodb-001`, `cosmos-ru-002`).

| | v4 (51 entries) | v5 (63 entries) | v5, pre-existing 51 only |
|---|---|---|---|
| 100% key-fact coverage | 48/51* | 55/63 | 47/51 |
| Material errors | 1 (`my-innodb-001`) | 2 (`my-innodb-001`, `cosmos-ru-002`) | 1 |
| **Raw fully-correct** | 92.2%* | **53/63 = 84.1%** | **46/51 = 90.2%** |
| Scoring-artifact exclusions | 2 | 5 | 2 |
| **Human-adjusted fully-correct** | 96.1%* | **58/63 = 92.1%** | **48/51 = 94.1%** |

\* v4 figures are the corrected numbers from that baseline's own appendix, not its raw automated table.

**The isolated-regression column is the important one.** Restricting to only the 51 entries that existed before this phase — removing every new CosmosDB entry from the denominator entirely — correctness still dipped (92.2%→90.2% raw, 96.1%→94.1% adjusted), entirely because of `redis-syn-001`. Every prior DB addition (MySQL, Redis) left the pre-existing entries completely untouched; this is the first one that didn't, and it's a structural retrieval-ranking issue, not a fluke of one bad generation.

### Recommendation before the next addition

Two items are ready for a decision, not further deferral:

1. **`my-innodb-001`** — three identical runs of the same fabrication is enough evidence this is a genuine, stable Category A gap (the FULLTEXT-bearing chunk doesn't rank in top-4 for "what is the InnoDB storage engine" phrasing), not noise. Worth an actual retrieval fix now rather than continued logging.
2. **Two-DB comparison queries need a structural fix**, same class as the single-DB `detect_db_filter()` fix, before the next KB addition makes `redis-syn-001`'s failure mode more common across more comparison pairs.
