# Azure Cosmos DB for NoSQL — Consistency Levels and Transaction Scope

Source: https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels
and https://learn.microsoft.com/en-us/azure/cosmos-db/nosql/database-transactions-optimistic-concurrency
Applies to: Azure Cosmos DB for NoSQL

## Why this is the ACID-equivalent document for Cosmos DB

Cosmos DB does not offer a single fixed isolation level the way PostgreSQL
or MySQL do, and it does not offer cross-partition, multi-document ACID
transactions the way MongoDB's replica-set transactions do. Instead it
offers two separate, deliberately different levers: a **tunable consistency
level** that trades off read freshness against latency/availability, and a
**transaction scope that is limited to a single logical partition**. Both
are direct architectural consequences of the partitioning model described
in data-model-partitioning.md.

## The five consistency levels

Set at the account level (overridable per-request, weaker than the account
default only):

1. **Strong** — reads always return the most recent committed write; the
   highest consistency, at the cost of higher latency and reduced
   availability during regional failover.
2. **Bounded Staleness** — reads lag writes by at most a configured number
   of versions or a configured time interval, whichever comes first;
   guarantees are stronger than eventual but reads may not reflect the very
   latest write.
3. **Session** (the default) — within a single client "session" (tracked
   via a session token), a client always sees its own writes and
   monotonically advancing reads; other clients may see slightly stale
   data. This is the recommended default for most applications because it
   gives read-your-own-writes guarantees without Strong's latency cost.
4. **Consistent Prefix** — reads never see out-of-order writes (no gaps or
   reordering), but may lag behind the latest write.
5. **Eventual** — the weakest level: no ordering guarantee across replicas,
   lowest latency, highest availability.

Contrast with the other databases in this knowledge base: PostgreSQL and
MySQL expose isolation levels that govern what one transaction sees of
others (Read Committed, Repeatable Read, Serializable); MongoDB exposes read
concerns/write concerns tied to replica-set acknowledgment. Cosmos DB's five
levels are a distinct, comparatively unique axis: they primarily govern
cross-region and cross-replica read freshness in a globally distributed
system, which is a different problem than what PostgreSQL/MySQL isolation
levels solve for a single-region system.

## Transaction scope: single logical partition only

Cosmos DB for NoSQL provides atomic, all-or-nothing execution only **within
one logical partition**, via two mechanisms:

- **Stored procedures** — JavaScript functions registered on a container
  and executed server-side; all operations a stored procedure performs
  against items sharing one partition key commit or roll back together.
- **TransactionalBatch** (available in the .NET and Java SDKs) — a batch of
  point operations (create/read/replace/upsert/delete) against items that
  all share the same partition key value, submitted as a single atomic unit
  without writing a stored procedure.

There is **no cross-partition transaction** in Cosmos DB for NoSQL — an
operation that needs atomicity across items in different logical partitions
is not supported directly and must be handled at the application level
(e.g. the Saga pattern with compensating actions). This is a materially
different guarantee from MongoDB, whose multi-document transactions since
4.0/4.2 explicitly do span multiple documents, collections, and even shards
in a sharded cluster — do not assume Cosmos DB transaction scope matches
MongoDB transaction scope just because both are JSON/document-oriented
databases.

## Optimistic concurrency

Every item carries an `_etag` property that changes on every write. Clients
can pass an `If-Match` header (or SDK equivalent) with a previously-read
`_etag` to make an update conditional on nothing else having changed the
item since — Cosmos DB's mechanism for optimistic concurrency control,
conceptually similar in purpose to PostgreSQL's `SELECT ... FOR UPDATE` or
an application-level version-column pattern, but implemented as a built-in
per-item property rather than something you model yourself.
