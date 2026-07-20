# MySQL 8.4 — Transactions and ACID (InnoDB)

Source: https://dev.mysql.com/doc/refman/8.4/en/commit.html and
https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-model.html
Applies to: MySQL 8.4 (InnoDB storage engine — MyISAM tables are NOT
transactional; transactional guarantees below assume InnoDB)

## Transaction basics and autocommit

MySQL runs with `autocommit=1` by default: every statement is its own
transaction, committed as soon as it succeeds. A multi-statement transaction
is opened with `START TRANSACTION` (or `BEGIN`), which suspends autocommit
until `COMMIT` or `ROLLBACK`:

```sql
START TRANSACTION;
UPDATE accounts SET balance = balance - 100.00 WHERE name = 'Alice';
UPDATE accounts SET balance = balance + 100.00 WHERE name = 'Bob';
COMMIT;
```

InnoDB is fully ACID: atomicity and durability come from the redo log
(write-ahead logging, flushed at commit when
`innodb_flush_log_at_trx_commit=1`, the default) and the doublewrite buffer;
consistency from constraint enforcement (primary/foreign keys, UNIQUE,
NOT NULL, and CHECK constraints — CHECK is enforced since MySQL 8.0.16);
isolation from the model described in the InnoDB locking document.

## Implicit commits — a major MySQL-specific gotcha

Many statements implicitly commit the current transaction before executing —
most DDL (CREATE/ALTER/DROP TABLE, CREATE INDEX, TRUNCATE TABLE), account
management statements, and `LOCK TABLES`. You cannot roll back a DDL
statement, and issuing DDL mid-transaction silently commits everything before
it. This differs sharply from PostgreSQL, where DDL is transactional and can
be rolled back inside a transaction block. MySQL 8.0+ does make each DDL
statement itself *atomic* (it fully happens or fully doesn't — the atomic DDL
feature), but atomic is not the same as transactional/rollbackable.

## Savepoints

```sql
START TRANSACTION;
UPDATE accounts SET balance = balance - 100.00 WHERE name = 'Alice';
SAVEPOINT before_bob;
UPDATE accounts SET balance = balance + 100.00 WHERE name = 'Bob';
ROLLBACK TO SAVEPOINT before_bob;  -- undo only the second update
COMMIT;
```

`RELEASE SAVEPOINT` discards a savepoint without rolling back. Savepoints are
released by COMMIT or a full ROLLBACK.

## Isolation levels (summary)

Default: **REPEATABLE READ** — note this is stricter-by-default than
PostgreSQL, whose default is Read Committed. Change per session with
`SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;` or globally via the
`transaction_isolation` variable. Details of the consistent-read and locking
behavior per level are in the InnoDB locking document.

## Durability tuning

- `innodb_flush_log_at_trx_commit = 1` (default): redo log flushed to disk at
  each commit — full ACID durability.
- `= 2`: written at commit, flushed once per second — up to ~1s of committed
  transactions can be lost on OS/power failure, but not on a MySQL-only crash.
- `= 0`: written and flushed once per second — fastest, least durable.
This is the rough analogue of PostgreSQL's `synchronous_commit = off`
tradeoff, but configured globally rather than per transaction.

## Storage engine caveat

`ENGINE=InnoDB` is the default for new tables. Tables created with
`ENGINE=MyISAM` (legacy) have no transactions, no row-level locking (table
locks only), and no crash-safe recovery — a MyISAM table inside a
"transaction" simply ignores ROLLBACK. Mixed-engine transactions are
therefore not atomic; check `SHOW CREATE TABLE` when auditing an older
schema, and convert with `ALTER TABLE t ENGINE=InnoDB`.
