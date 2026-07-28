# MySQL 8.4 — InnoDB Locking and Isolation Model

Source: https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-transaction-model.html
Applies to: MySQL 8.4 (InnoDB storage engine)

## What the InnoDB storage engine is

InnoDB has been the default MySQL storage engine since MySQL 5.5, and is the
recommended engine for essentially all new tables. It is fully ACID-compliant,
supports row-level locking (as opposed to MyISAM's table-level locking),
foreign key constraints, and crash recovery via its own redo/undo log. As of
MySQL 5.6+ (and so, throughout the entire 8.x line including 8.4), InnoDB also
supports FULLTEXT indexes natively — this was a MyISAM-only feature in older
MySQL versions (5.5 and earlier), but that limitation no longer applies and
should not be cited as a current InnoDB limitation. InnoDB also supports
spatial (R-tree) indexes since 5.7. See indexing.md for how InnoDB's
clustered index works, and below for its locking and isolation model.

## How InnoDB concurrency differs from PostgreSQL's MVCC

InnoDB combines multi-versioned consistent reads with a locking system that
PostgreSQL does not have. Plain SELECTs are nonlocking consistent reads served
from undo logs (similar in spirit to PostgreSQL snapshots), but InnoDB keeps
exactly one current row version in the clustered index and reconstructs older
versions from undo information on demand — old versions are not separate rows
in the table, so there are no dead tuples and no VACUUM. Cleanup of undo
history is done by background purge threads. The flip side: InnoDB relies on
explicit row locking (record, gap, and next-key locks) for writes and locking
reads, and its default isolation level is REPEATABLE READ — not READ COMMITTED
as in PostgreSQL.

## Consistent nonlocking reads

Under REPEATABLE READ (the default), the first plain SELECT in a transaction
establishes the snapshot; all subsequent plain SELECTs in that transaction see
data as of that snapshot. Under READ COMMITTED, each SELECT gets a fresh
snapshot. Consistent reads do not set any locks, so they never block writers
and writers never block them.

## Locking reads

`SELECT ... FOR UPDATE` locks the scanned index records with exclusive locks;
`SELECT ... FOR SHARE` takes shared locks. Locking reads, UPDATE, and DELETE
read the *latest committed* version of each row (not the snapshot), which can
surprise users mixing plain and locking reads in one REPEATABLE READ
transaction. MySQL 8.0+ supports `NOWAIT` and `SKIP LOCKED` modifiers on
locking reads for queue-style workloads.

## Record, gap, and next-key locks

InnoDB row locks are really index-record locks, and they come in three forms:

- **Record lock** — locks a single index record.
- **Gap lock** — locks the gap between index records, preventing other
  transactions from inserting into that gap.
- **Next-key lock** — a record lock plus the gap before the record; this is
  the default unit for locking scans under REPEATABLE READ.

Next-key locking is how InnoDB prevents phantom rows: a locking scan of a
range locks both the matching records and the gaps between them, so no new
row can be inserted into the scanned range until the transaction ends. This
is a genuine architectural difference from PostgreSQL, which has no gap
locks — PostgreSQL prevents phantoms with pure snapshot visibility
(Repeatable Read) and detects serialization anomalies (Serializable/SSI)
rather than blocking inserts into ranges. Under MySQL's READ COMMITTED, gap
locking is disabled for ordinary scans (only record locks are taken), which
permits phantoms but reduces lock contention and deadlocks.

## Isolation levels

InnoDB supports all four SQL isolation levels: READ UNCOMMITTED,
READ COMMITTED, REPEATABLE READ (default), and SERIALIZABLE.

- REPEATABLE READ (default): consistent-read snapshot per transaction +
  next-key locking on locking operations.
- READ COMMITTED: per-statement snapshots, no gap locks in ordinary scans;
  requires row-based binary logging.
- SERIALIZABLE: like REPEATABLE READ but plain SELECTs are implicitly
  converted to `SELECT ... FOR SHARE`, so readers block writers — unlike
  PostgreSQL's Serializable, which stays nonblocking and aborts conflicting
  transactions instead.

Set with `SET [SESSION|GLOBAL] TRANSACTION ISOLATION LEVEL ...` or the
`transaction_isolation` system variable.

## Deadlocks

Because writes take locks incrementally (row by row, gap by gap), deadlocks
are a normal event in InnoDB. Deadlock detection is on by default
(`innodb_deadlock_detect`); when a deadlock is found, InnoDB rolls back the
transaction with the smallest number of modified rows and returns error 1213
(`ER_LOCK_DEADLOCK`). Applications should be written to retry. Lock waits
that are not deadlocks time out after `innodb_lock_wait_timeout` (default 50
seconds) with error 1205.

## Practical implications

- Keep transactions short: undo history and held locks both grow with
  transaction lifetime; long transactions delay purge (history list growth,
  the InnoDB analogue of PostgreSQL bloat).
- Index your WHERE clauses: without a usable index, a locking UPDATE/DELETE
  scan locks every scanned row (and gaps under REPEATABLE READ), not just the
  matching ones.
- If you need PostgreSQL-like READ COMMITTED semantics with fewer gap-lock
  deadlocks, setting `transaction_isolation = READ-COMMITTED` is common in
  practice, at the cost of allowing phantoms.
