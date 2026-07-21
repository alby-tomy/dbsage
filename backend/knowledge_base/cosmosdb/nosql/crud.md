# Azure Cosmos DB for NoSQL — Query Language, Item CRUD, and TTL

Source: https://learn.microsoft.com/en-us/azure/cosmos-db/nosql/query/select
and https://learn.microsoft.com/en-us/azure/cosmos-db/nosql/how-to-dotnet-crud
and https://learn.microsoft.com/en-us/azure/cosmos-db/nosql/time-to-live
Applies to: Azure Cosmos DB for NoSQL

## The query language looks like SQL but is not full SQL

```sql
SELECT c.name, c.price
FROM c
WHERE c.category = "electronics" AND c.price > 100
ORDER BY c.price DESC
```

`c` (or any alias) refers to the container being queried — there is no
table name in the `FROM` clause, because a query always targets exactly one
container. Key differences from PostgreSQL/MySQL SQL, despite the familiar
keywords:

- **No cross-container JOINs.** The only `JOIN` form is a self-join that
  flattens an array property within the *same* document (the rough
  equivalent of MongoDB's `$unwind`), e.g.
  `SELECT c.name, tag FROM c JOIN tag IN c.tags`. Modeling relationships
  that need real joins means embedding data in one document (denormalizing,
  as MongoDB also recommends) or doing multiple queries client-side.
- **Schemaless by item**: `c.price` on an item that lacks a `price`
  property simply evaluates to `undefined`, not an error, and is excluded
  from equality/range filters rather than raising anything.
- **Every query is scoped to a container**, and a query without an exact
  partition-key-value filter fans out to every physical partition (a
  "cross-partition query") — more expensive in RU and higher latency than
  a query confined to one partition key value.

## Item CRUD

CRUD operations are exposed through SDKs (or the REST API), not a
`psql`/`mongosh`-style shell language:

```javascript
// Create
await container.items.create({ id: "1", category: "electronics", name: "Cheese", price: 9.99 });

// Point read — cheapest possible read, requires id + partition key value
await container.item("1", "electronics").read();

// Query (SQL-like, above)
const { resources } = await container.items.query(
  "SELECT * FROM c WHERE c.category = @cat",
  { parameters: [{ name: "@cat", value: "electronics" }] }
).fetchAll();

// Replace / Upsert
await container.item("1", "electronics").replace({ id: "1", category: "electronics", name: "Cheese", price: 8.99 });
await container.items.upsert({ id: "1", category: "electronics", name: "Cheese", price: 7.99 });

// Delete — also requires the partition key value
await container.item("1", "electronics").delete();
```

Every point operation (read, replace, delete) requires both the item `id`
and its partition key value — you cannot address an item by `id` alone if
the container's partition key is a different property, unlike a relational
table's primary key or a MongoDB `_id` lookup, which need no second value.

## Time-to-live (TTL)

Cosmos DB for NoSQL supports per-item and per-container TTL, expiring and
deleting items automatically — a third distinct TTL mechanism from the
other two databases in this knowledge base with expiry features:

```javascript
// Enable TTL on a container with a 24-hour default (in seconds)
{ "id": "sessions", "defaultTtl": 86400 }

// Individual item overriding the container default
{ "id": "session:1", "ttl": 3600 }     // this item expires in 1 hour
{ "id": "session:2", "ttl": -1 }       // this item never expires, even if defaultTtl is set
```

- If a container has no `defaultTtl` set, per-item `ttl` values are ignored
  entirely — TTL must be enabled at the container level first.
- Expired items are deleted by a background process (not instantly at the
  exact expiry second) and are excluded from query results once expired,
  regardless of whether the background deletion has physically run yet.
- This is closer in spirit to **MongoDB's TTL index** (a background sweep,
  configured per collection via `expireAfterSeconds`, values evaluated
  lazily/periodically) than to **Redis's `EXPIRE`/`TTL` commands** (a
  first-class per-key primitive with both passive/lazy and active
  background expiration, enforced by the same single-threaded engine that
  serves reads). Do not assume Cosmos DB's TTL performs an instant,
  Redis-style deletion the moment the TTL elapses, and do not assume it
  requires a MongoDB-style secondary index object the way MongoDB TTL
  indexes do — Cosmos DB TTL is a plain property on the item/container,
  not an index.

## Other Cosmos DB APIs (out of scope for this document set)

Azure Cosmos DB also exposes wire-compatible API surfaces for **MongoDB**,
**Cassandra**, **Gremlin** (graph), and **Table** workloads on top of the
same underlying engine and partitioning model described in this knowledge
base. "Azure Cosmos DB for MongoDB" accepts real MongoDB driver traffic and
a large subset of MongoDB query syntax, but it is a different runtime from
self-hosted/Atlas MongoDB — feature support, index behavior, and RU-based
costing underneath differ from native MongoDB, and its consistency/
throughput model is governed by the same concepts as the NoSQL API
(partition keys, RUs, the five consistency levels), not by MongoDB's own
replica-set write/read concerns. This document set covers the NoSQL/SQL API
only; do not infer Cosmos DB for MongoDB API syntax from either native
MongoDB syntax or from the NoSQL API's SQL-like query language above.
