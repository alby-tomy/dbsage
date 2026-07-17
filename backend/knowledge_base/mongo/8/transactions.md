# MongoDB 8.0 — Transactions and the Atomicity Model

Source: https://www.mongodb.com/docs/manual/core/transactions/ (MongoDB 8.0 Manual)
Applies to: MongoDB 8.0

## Single-document atomicity is the default model

In MongoDB, a write operation on a single document is always atomic — even if
the operation modifies multiple embedded documents and arrays inside it. This is
the foundation of MongoDB's data model: because related data can be embedded in
one document, a well-designed schema often makes multi-document transactions
unnecessary. Denormalized, embedded data models remain the officially
recommended first choice; distributed multi-document transactions should not be
a substitute for effective schema design.

## Multi-document transactions

For situations that genuinely require atomicity of reads and writes across
multiple documents or collections, MongoDB supports distributed multi-document
ACID transactions — on replica sets (since 4.0) and sharded clusters (since
4.2). Within a transaction, either all data changes are saved on commit, or all
are discarded on abort; no data change is visible outside the transaction until
it commits.

```javascript
const session = db.getMongo().startSession();
session.startTransaction({
  readConcern: { level: "snapshot" },
  writeConcern: { w: "majority" }
});
try {
  const orders = session.getDatabase("shop").orders;
  const stock  = session.getDatabase("shop").stock;
  orders.insertOne({ item: "abc", qty: 100 }, { session });
  stock.updateOne({ sku: "abc" }, { $inc: { qty: -100 } }, { session });
  session.commitTransaction();
} catch (error) {
  session.abortTransaction();
  throw error;
} finally {
  session.endSession();
}
```

Transactions are associated with a session, and every operation in the
transaction must pass the session. Official drivers provide a callback API
(`withTransaction`) that starts the transaction, runs the callback, commits,
and automatically retries on transient transaction errors.

## Read and write concerns in transactions

- Transactions use **snapshot isolation**: with `readConcern: "snapshot"` and
  majority write concern, operations in the transaction read from a consistent
  snapshot of majority-committed data.
- Commit with `writeConcern: { w: "majority" }` (the default for transactions)
  to guarantee the transaction is durable across replica set member failures.
- If a transaction conflicts with a concurrent write (write conflict), it
  aborts with a transient error and should be retried; the callback API does
  this automatically.

## Operational limits and guidance

- A transaction has a default lifetime limit of 60 seconds
  (`transactionLifetimeLimitSeconds`); longer transactions are aborted.
- All data changes of a transaction must fit the constraints of the oplog
  entry mechanism; since 4.2 a transaction's changes are written across
  multiple oplog entries as needed, each up to the 16 MB BSON limit.
- Transactions hold locks and cache resources: keep them short, touch as few
  documents as practical (as a guideline, batch beyond ~1,000 modified
  documents into multiple transactions), and avoid long-running operations
  inside them.
- DDL-style operations (e.g. creating collections/indexes) inside transactions
  are restricted; transactions cannot write to capped collections or system
  collections.
- On sharded clusters, avoid targeting operations in one transaction across
  many shards when possible — cross-shard transactions cost more coordination.

## Contrast with relational transactions

Where PostgreSQL and other relational databases assume multi-row transactions
as the norm, MongoDB's model inverts the default: model data so a unit of work
is one document (atomic for free), and reach for multi-document transactions as
the exception. When you do use them, they provide comparable ACID guarantees
(snapshot isolation, majority durability) at a real performance and operational
cost.
