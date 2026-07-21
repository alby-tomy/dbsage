# Azure Cosmos DB for NoSQL — Data Model and Partitioning

Source: https://learn.microsoft.com/en-us/azure/cosmos-db/resource-model and
https://learn.microsoft.com/en-us/azure/cosmos-db/partitioning-overview
Applies to: Azure Cosmos DB for NoSQL (formerly called the SQL API / Core
API — the native, non-wire-compatible API surface). This document does not
cover the Cosmos DB APIs for MongoDB, Cassandra, Gremlin, or Table, which
expose different wire protocols and some different runtime behavior on top
of the same underlying engine.

## A note on "version" for Cosmos DB

Unlike PostgreSQL, MySQL, MongoDB, or Redis, Cosmos DB is a continuously
deployed managed service with no customer-facing server version number to
pin a document set to — Microsoft updates the backend transparently. The
meaningful "version" axis for this knowledge base is therefore the **API
surface** (NoSQL/SQL vs MongoDB vs Cassandra vs Gremlin vs Table), not a
release number. Client behavior is instead governed by SDK version and the
`x-ms-version` REST API request header, which is out of scope here.

## Resource hierarchy

```
Azure Cosmos DB account
  └── Database
        └── Container
              └── Item (a JSON document)
```

A **container** is the unit of scalability and the closest analogue to a
relational table or a MongoDB collection — but unlike either, a container
has no fixed schema and every item in it can have a different shape. Query
and index behavior are configured per container, not per item.

## Partition keys: the central design decision

Every container must declare a **partition key** — a JSON property path
(e.g. `/tenantId`) present in every item — at container creation time, and
it generally cannot be changed afterward without recreating the container
and rewriting the data. This is a much higher-stakes, earlier decision than
choosing an index in a relational database: the partition key determines
both cost and scalability ceiling, not just query speed.

- **Logical partition**: all items sharing one partition key value. A single
  logical partition is capped at 20 GB.
- **Physical partition**: the actual storage/compute unit Cosmos DB manages
  behind the scenes; Cosmos DB transparently splits and rebalances physical
  partitions as data and throughput grow — this part is not something you
  configure directly, unlike manually defining shard keys and shard
  placement in other distributed systems.
- A good partition key has high cardinality and spreads both storage and
  request volume evenly (avoiding "hot partitions"); it should also match
  your most common filter, since queries that include an exact partition
  key value can be routed to a single physical partition instead of
  fanning out to all of them.
- **Point reads** — reading a single item by its `id` *and* partition key
  value together — are the cheapest and fastest operation Cosmos DB
  supports, and are the recommended access pattern wherever the calling
  code already knows both values.

Hierarchical (multi-level) partition keys — using up to three properties
together as a composite partition key — are supported as a newer option for
cases where a single property doesn't have high enough cardinality on its
own.

## Automatic indexing

By default, Cosmos DB for NoSQL **automatically indexes every property of
every item**, with no manual `CREATE INDEX` step — a sharp contrast with
PostgreSQL, MySQL, and MongoDB, which all index nothing until you explicitly
say so. This makes ad hoc queries fast out of the box, at the cost of extra
write RU consumption and storage for indexing properties you may never
query. The default indexing policy can be customized (an "indexing policy"
document per container) to include or exclude specific property paths, which
is the standard optimization once real query patterns are known — the
inverse workflow of the other databases in this knowledge base, where you
start with no indexes and add them as needed.
