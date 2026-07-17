# PostgreSQL 17 — Transactions and ACID

Source: https://www.postgresql.org/docs/17/tutorial-transactions.html and
https://www.postgresql.org/docs/17/transaction-iso.html
Applies to: PostgreSQL 17

## Transaction basics

A transaction bundles multiple steps into a single all-or-nothing operation:
the intermediate states are not visible to other concurrent transactions, and if
any step fails the transaction aborts and none of the steps affect the database.
PostgreSQL transactions are fully ACID:

- **Atomicity** — all statements in a transaction commit or roll back as a
  unit (`BEGIN` ... `COMMIT` / `ROLLBACK`).
- **Consistency** — constraints (primary keys, foreign keys, CHECK, UNIQUE,
  NOT NULL) are enforced; a transaction moves the database from one valid state
  to another.
- **Isolation** — concurrent transactions do not see each other's uncommitted
  work; the level of isolation is configurable (see below).
- **Durability** — once committed, a transaction's effects survive crashes,
  guaranteed by write-ahead logging (WAL) flushed to durable storage at commit.

```sql
BEGIN;
UPDATE accounts SET balance = balance - 100.00 WHERE name = 'Alice';
UPDATE accounts SET balance = balance + 100.00 WHERE name = 'Bob';
COMMIT;
```

PostgreSQL treats every standalone statement as its own implicit transaction —
a statement that completes successfully is implicitly committed.

## Savepoints

Savepoints allow partial rollback within a transaction:

```sql
BEGIN;
UPDATE accounts SET balance = balance - 100.00 WHERE name = 'Alice';
SAVEPOINT before_bob;
UPDATE accounts SET balance = balance + 100.00 WHERE name = 'Bob';
ROLLBACK TO before_bob;  -- undo only the second update
UPDATE accounts SET balance = balance + 100.00 WHERE name = 'Carol';
COMMIT;
```

`ROLLBACK TO` is the only way to regain control of a transaction block that was
put in aborted state by an error, without rolling it back completely.

## Isolation levels

SQL defines four isolation levels; PostgreSQL implements three distinct
behaviors (Read Uncommitted behaves identically to Read Committed — you can
never read uncommitted data in PostgreSQL):

- **Read Committed** (default) — each statement sees a snapshot of data
  committed before that statement began. Two successive SELECTs in one
  transaction can see different data if other transactions commit in between
  (nonrepeatable reads and phantom reads are possible).
- **Repeatable Read** — the whole transaction sees a snapshot taken at its
  first statement. Nonrepeatable and phantom reads cannot occur. Concurrent
  updates to the same row cause a serialization failure
  (`could not serialize access due to concurrent update`), and the application
  must retry.
- **Serializable** — the strictest level; behaves like Repeatable Read but
  additionally detects situations where the interleaving of transactions is
  inconsistent with any serial (one-at-a-time) execution, using Serializable
  Snapshot Isolation (SSI). On conflict it raises a serialization failure to be
  retried. Applications using Serializable must be prepared to retry
  transactions.

```sql
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ;
...
COMMIT;
```

## Row-level locking behavior

Under Read Committed, an UPDATE/DELETE that targets a row concurrently modified
by another uncommitted transaction waits for that transaction; if the other
transaction commits, the second updater re-evaluates its WHERE condition against
the updated row version and proceeds if it still matches. Explicit row locks are
available via `SELECT ... FOR UPDATE` / `FOR SHARE`. Two transactions updating
the same row serialize on the row lock; readers are never blocked by writers
thanks to MVCC.

## Practical guidance

- Keep transactions short: long-open transactions hold back VACUUM cleanup and
  increase lock contention.
- Use Read Committed unless you have a correctness reason for stronger
  isolation; when you do need it, implement retry loops for serialization
  failures.
- Durability can be traded for latency per-transaction with
  `SET LOCAL synchronous_commit = off` (recent committed transactions may be
  lost on crash, but the database cannot be corrupted by this setting).
