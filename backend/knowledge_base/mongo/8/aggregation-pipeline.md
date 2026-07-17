# MongoDB 8.0 — Aggregation Pipeline

Source: https://www.mongodb.com/docs/manual/core/aggregation-pipeline/ (MongoDB 8.0 Manual)
Applies to: MongoDB 8.0

## What the aggregation pipeline is

An aggregation pipeline consists of one or more stages that process documents.
Each stage performs an operation on the input documents — filtering, grouping,
reshaping, computing values — and passes its output documents to the next stage.
It is MongoDB's primary tool for analytics, reporting, and multi-collection
operations, and its `$lookup` stage is the closest equivalent to a relational
JOIN.

```javascript
db.orders.aggregate([
  { $match: { status: "urgent" } },
  { $group: { _id: "$productName", sumQuantity: { $sum: "$quantity" } } }
])
```

The pipeline runs `$match` first (select documents), then `$group` (aggregate
per product). Documents flow through stages in order; the output is a cursor of
result documents.

## Core stages

- **$match** — filters documents using the same query syntax as `find()`.
  Place `$match` as early as possible: it reduces the number of documents later
  stages must process, and an early `$match` can use indexes.
- **$group** — groups documents by a key expression (`_id`) and computes
  accumulators per group: `$sum`, `$avg`, `$min`, `$max`, `$push`, `$addToSet`,
  `$first`, `$last`, `$count`.
- **$project** — reshapes documents: include/exclude fields, rename, compute
  new fields with expressions.
- **$sort**, **$limit**, **$skip** — ordering and pagination of the document
  stream.
- **$unwind** — deconstructs an array field, outputting one document per array
  element; commonly paired with `$group` to aggregate over array contents.
- **$lookup** — left outer join to another collection in the same database
  (see below).
- **$addFields / $set** — add computed fields without removing existing ones.
- **$out / $merge** — write pipeline results to a collection.

## $lookup: the JOIN equivalent

`$lookup` performs a left outer join and adds an array field containing the
matching documents from the joined collection:

```javascript
db.orders.aggregate([
  {
    $lookup: {
      from: "customers",
      localField: "customer_id",
      foreignField: "_id",
      as: "customer"
    }
  },
  { $unwind: "$customer" }
])
```

Every output order document gains a `customer` array with matching customer
documents; `$unwind` flattens it to one joined document per match, which is the
closest shape to a SQL `JOIN` result. A more general form of `$lookup` accepts a
sub-pipeline (`let` + `pipeline`) for join conditions beyond simple field
equality. `$lookup` requires the joined collection to be in the same database.

## Expressions

Stages accept expression operators for computed values: arithmetic
(`$add`, `$multiply`), string (`$concat`, `$toLower`), conditional (`$cond`,
`$ifNull`, `$switch`), date (`$dateToString`, `$dateDiff`), array (`$size`,
`$filter`, `$map`), and type conversion (`$convert`, `$toInt`). Field paths are
referenced with a `$` prefix (`"$quantity"`); accumulator context applies inside
`$group`.

## Performance and limits

- Pipeline optimization: the server may reorder and coalesce stages (e.g. move
  a `$match` before a `$project` it does not depend on). Still, write pipelines
  with `$match` and `$sort` early so indexes can be used — an index can serve a
  leading `$match`/`$sort`, but once documents are transformed, later stages
  cannot use indexes.
- Each output document is subject to the 16 MB BSON document size limit.
- Stages that need more than 100 MB of memory (large `$group`/`$sort`) require
  `allowDiskUse: true`, or fail; in MongoDB 6.0+ `allowDiskUseByDefault` is
  enabled server-side by default.
- `explain()` on an aggregation shows whether the leading stages used an index.
