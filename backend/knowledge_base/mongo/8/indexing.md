# MongoDB 8.0 — Indexes

Source: https://www.mongodb.com/docs/manual/indexes/ (MongoDB 8.0 Manual)
Applies to: MongoDB 8.0

## Index basics and syntax

Indexes support efficient execution of queries; without them, MongoDB must scan
every document in a collection (a collection scan, `COLLSCAN` in explain
output). Every collection automatically has a unique index on `_id`, which
cannot be dropped.

```javascript
db.orders.createIndex({ customer_id: 1 })          // ascending single-field
db.orders.createIndex({ customer_id: 1, date: -1 }) // compound
db.orders.dropIndex("customer_id_1")
db.orders.getIndexes()
```

Index builds since MongoDB 4.2 use an optimized process that only briefly locks
the collection at the start and end of the build, so building an index does not
block reads/writes for the duration.

## Compound indexes and the ESR rule

A compound index indexes multiple fields with a defined order and sort
direction. Field order matters: the index is usable by queries on a prefix of
the indexed fields (`{a: 1, b: 1, c: 1}` serves queries on `a`, on `a + b`, and
on `a + b + c`, but not efficiently on `b` alone).

The official guideline for ordering fields is the **ESR rule**: place fields
tested for **E**quality first, then fields used for **S**orting, then fields
tested by **R**ange. This lets the index satisfy the equality filter, deliver
documents already in sort order (avoiding an in-memory sort), and finally narrow
by range.

## Index types

- **Single field** — ascending (1) or descending (-1) on one field; can index
  fields inside embedded documents using dot notation (`"address.zip"`).
- **Compound** — up to 32 fields; see ESR rule above.
- **Multikey** — created automatically when an indexed field holds an array;
  MongoDB indexes each array element. A compound multikey index may include at
  most one array-valued field per document.
- **Text search / Atlas Search** — `text` indexes support keyword search on
  string content (one text index per collection); on Atlas, Atlas Search is the
  recommended full-text solution.
- **Geospatial** — `2dsphere` indexes support queries on GeoJSON geometry
  (containment, intersection, proximity).
- **Hashed** — indexes the hash of a field's value; used mainly to support
  hashed sharding.
- **Wildcard** — indexes arbitrary/unknown field paths (`{"$**": 1}`), for
  schemas with unpredictable attribute names.

## Index properties

- **Unique** — rejects duplicate values: `createIndex({email: 1}, {unique: true})`.
- **Partial** — indexes only documents matching a filter, reducing size and
  write cost:

  ```javascript
  db.orders.createIndex(
    { customer_id: 1 },
    { partialFilterExpression: { status: "open" } }
  )
  ```

- **TTL** — automatically deletes documents after a time-to-live on a date
  field: `createIndex({createdAt: 1}, {expireAfterSeconds: 3600})`.
- **Sparse** — skips documents missing the indexed field (partial indexes are
  the preferred, more expressive superset).
- **Hidden** — hidden from the query planner without being dropped, to evaluate
  the impact of removing an index safely.

## Covered queries and performance

A query is **covered** when an index contains all the fields the query filters
on and returns — MongoDB answers it from the index alone without fetching
documents. Use `explain("executionStats")` to verify a query uses an index
(`IXSCAN` vs `COLLSCAN`) and to compare `totalDocsExamined` against
`nReturned`. Indexes carry write overhead: each insert/update/delete must
maintain every index on the collection, so drop indexes that queries do not
use.
