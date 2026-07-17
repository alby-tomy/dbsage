# MongoDB 8.0 — Core CRUD Syntax

Source: https://www.mongodb.com/docs/manual/crud/ (MongoDB 8.0 Manual)
Applies to: MongoDB 8.0

## Insert

```javascript
db.users.insertOne({ name: "Ada", email: "ada@example.com", tags: ["admin"] })

db.users.insertMany([
  { name: "Grace", email: "grace@example.com" },
  { name: "Edsger", email: "ew@example.com" }
])
```

If a document omits `_id`, the driver/server generates an ObjectId for it.
`insertMany` is ordered by default: on error it stops at the failing document;
pass `{ ordered: false }` to continue past failures.

## Find (query)

```javascript
db.users.findOne({ email: "ada@example.com" })

db.orders.find({ status: "open", total: { $gt: 100 } })
  .sort({ created_at: -1 })
  .limit(20)

// Projection: return only selected fields
db.users.find({ tags: "admin" }, { name: 1, email: 1, _id: 0 })
```

Common query operators:

- Comparison: `$eq`, `$ne`, `$gt`, `$gte`, `$lt`, `$lte`, `$in`, `$nin`
- Logical: `$and`, `$or`, `$not`, `$nor`
- Element: `$exists`, `$type`
- Array: `$all`, `$elemMatch`, `$size`
- Evaluation: `$regex`, `$expr`

Matching a field inside an embedded document uses dot notation:
`db.orders.find({ "shipping.city": "Oslo" })`. Matching a scalar against an
array field matches documents where any element equals the value.

## Update

```javascript
db.users.updateOne(
  { email: "ada@example.com" },
  { $set: { verified: true }, $inc: { logins: 1 } }
)

db.orders.updateMany(
  { status: "open", created_at: { $lt: cutoff } },
  { $set: { status: "expired" } }
)

// Upsert: insert if no document matches
db.counters.updateOne(
  { key: "hits" },
  { $inc: { value: 1 } },
  { upsert: true }
)

// Replace an entire document (except _id)
db.users.replaceOne({ email: "ada@example.com" }, { name: "Ada L", email: "ada@example.com" })
```

Common update operators: `$set`, `$unset`, `$inc`, `$mul`, `$rename`, `$min`,
`$max`, `$currentDate`; array update operators: `$push`, `$pull`, `$addToSet`,
`$pop`, and the positional operators `$`, `$[]`, `$[<identifier>]` for updating
matched array elements. Updates to a single document are atomic. Since MongoDB
4.2, the update argument may also be an aggregation pipeline
(`[{ $set: ... }, ...]`) for updates computed from existing field values.

## Delete

```javascript
db.sessions.deleteOne({ _id: sessionId })
db.sessions.deleteMany({ expires_at: { $lt: new Date() } })
db.logs.drop()  // drop the whole collection — faster than deleteMany({})
```

`findOneAndUpdate` / `findOneAndDelete` / `findOneAndReplace` atomically modify
one document and return it (before or after the change), useful for queue-like
patterns.

## Bulk writes

`bulkWrite` batches heterogeneous write operations in one call:

```javascript
db.items.bulkWrite([
  { insertOne: { document: { sku: "a1", qty: 10 } } },
  { updateOne: { filter: { sku: "b2" }, update: { $inc: { qty: -1 } } } },
  { deleteOne: { filter: { sku: "c3" } } }
], { ordered: true })
```

Write results report matched/modified/inserted/deleted counts; write concern is
configurable per operation (`w: "majority"` is the replica-set default).
