# PostgreSQL 17 — Multi-Version Concurrency Control (MVCC)

Source: https://www.postgresql.org/docs/17/mvcc.html (Chapter 13, Concurrency Control)
Applies to: PostgreSQL 17

## What MVCC is

PostgreSQL uses Multi-Version Concurrency Control (MVCC) to maintain data
consistency while allowing concurrent access. Unlike traditional locking, MVCC
means each SQL statement sees a snapshot of data as it was some time ago,
regardless of the current state of the underlying data. This prevents statements
from viewing inconsistent data produced by concurrent transactions performing
updates on the same rows, and provides transaction isolation for each database
session.

The main advantage of MVCC over locking is that reading never blocks writing and
writing never blocks reading. MVCC locks acquired for querying (reading) data do
not conflict with locks acquired for writing data. PostgreSQL maintains this
guarantee even when providing the strictest level of transaction isolation,
through the Serializable Snapshot Isolation (SSI) technique.

## Row versions: xmin and xmax

Internally, every row version (tuple) in a table carries system columns that
implement MVCC:

- `xmin` — the transaction ID (XID) of the inserting transaction for this row
  version.
- `xmax` — the transaction ID of the deleting transaction, or zero if the row
  version has not been deleted. A nonzero `xmax` in a visible row can also mean
  the deleting transaction has not committed yet, or that the delete was rolled
  back.

An UPDATE in PostgreSQL does not modify a row in place. It creates a new row
version (with a new `xmin`) and marks the old version as expired (setting its
`xmax`). Both versions coexist on disk until the old one is no longer visible to
any running transaction and is reclaimed.

## Snapshots and visibility

When a transaction reads data, PostgreSQL determines which row versions are
visible to it using a snapshot: the set of transaction IDs that had committed at
the time the snapshot was taken. A row version is visible if its inserting
transaction (`xmin`) committed before the snapshot and it was not deleted
(`xmax` empty), or its deleting transaction had not committed as of the snapshot.

In Read Committed isolation (the default), each statement takes a new snapshot,
so a statement sees all rows committed before that statement began. In
Repeatable Read and Serializable isolation, the snapshot is taken at the first
statement of the transaction and reused, so the whole transaction sees a single
consistent view of the database.

## Dead tuples, VACUUM, and autovacuum

Expired row versions ("dead tuples") accumulate as a side effect of UPDATE and
DELETE under MVCC. The VACUUM command reclaims the storage occupied by dead
tuples so it can be reused by new rows. Plain VACUUM runs in parallel with
normal reading and writing of the table; VACUUM FULL rewrites the table and
requires an exclusive lock.

PostgreSQL runs an autovacuum daemon by default, which automatically vacuums
tables when the number of dead tuples crosses configurable thresholds, and also
runs ANALYZE to keep planner statistics current. Long-running transactions delay
cleanup, because dead tuples cannot be removed while any snapshot might still
need them — this is why idle-in-transaction sessions cause table bloat.

## Transaction ID wraparound

Transaction IDs are 32-bit counters, so PostgreSQL must recycle them.
VACUUM "freezes" old committed row versions (marking them as visible to all
future transactions) so that XIDs can be reused safely. If a table goes too long
without vacuuming, the server first warns and eventually refuses to accept new
commands to protect data from wraparound; routine (auto)vacuuming prevents this
entirely.

## Practical implications

- Readers and writers do not block each other; two writers updating the same row
  do block (row-level lock) until the first transaction commits or aborts.
- Heavily updated tables need effective autovacuum settings to control bloat.
- `SELECT count(*)` and sequential scans see only tuples visible to the
  snapshot; index-only scans additionally rely on the visibility map maintained
  by VACUUM.
