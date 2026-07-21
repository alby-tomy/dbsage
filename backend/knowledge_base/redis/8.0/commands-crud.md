# Redis 8.0 — Core Commands (CRUD-equivalent operations)

Source: https://redis.io/docs/latest/commands/
Applies to: Redis 8.0

## There is no SQL — commands are type-specific

Redis has no unified INSERT/SELECT/UPDATE/DELETE syntax; each data type has
its own command set (see data-types.md). What follows is the cross-type
"CRUD-equivalent" surface: key management, transactions, and the two ways to
run server-side logic, since these are the commands that don't belong to any
single data type.

## Create/Update and Read at the key level

```
SET key value              -- create or overwrite, any string value
SETNX key value             -- set only if the key does not already exist
GET key
EXISTS key                  -- 1 or 0
TYPE key                    -- reports the value's data type
KEYS pattern                -- ⚠ O(n) full scan, blocks the server — never use in production
SCAN 0 MATCH "user:*" COUNT 100   -- cursor-based iteration, the production-safe alternative to KEYS
RENAME key newkey
```

`SCAN` (and its type-specific siblings `HSCAN`, `SSCAN`, `ZSCAN`) returns a
cursor and a batch of results; you call it repeatedly with the returned
cursor until it comes back as `0`, and it's safe to run against a live
production keyspace because it doesn't block.

## Delete

```
DEL key [key ...]            -- synchronous delete, can block on very large values
UNLINK key [key ...]         -- asynchronous delete (frees memory in a background thread) — prefer for large keys
FLUSHDB                      -- delete all keys in the current logical database
FLUSHALL                     -- delete all keys in all logical databases
```

`UNLINK` exists specifically because `DEL` on a very large value (e.g. a
million-member Set) can block the single-threaded server for a noticeable
time; `UNLINK` reclaims that memory off the main thread.

## Multiple logical databases

A single Redis server exposes 16 numbered logical databases by default
(`0`-`15`), selected per-connection with `SELECT n`. These are namespaces
within one server/instance — not separate schemas with independent
permissions, and cross-database operations (`MOVE key db`) exist but
multi-key commands cannot span databases. Redis Cluster mode supports only
database `0`.

## Transactions: MULTI/EXEC

```
MULTI
SET account:alice:balance 900
SET account:bob:balance 1100
EXEC
```

Commands queued between `MULTI` and `EXEC` run as an atomic, isolated batch —
no other client's commands interleave with them — but this is optimistic
queuing, not a relational transaction: there is no `ROLLBACK` for logic
errors. If a queued command has a syntax error, the whole transaction is
aborted at `EXEC`; but if a command is syntactically valid and fails at
runtime (e.g. `INCR` on a non-numeric string value), the other commands in
the batch still execute — partial application on runtime errors is expected
behavior, not a bug. `WATCH key` before `MULTI` adds optimistic locking:
`EXEC` aborts (returns nil) if a watched key changed since the `WATCH`.

## Server-side logic: Lua scripting and Functions

```
EVAL "return redis.call('GET', KEYS[1])" 1 mykey
```

`EVAL`/`EVALSHA` run a Lua script atomically on the server — the classic way
to do a read-modify-write as one atomic unit without round-tripping to the
client. Redis 7+ adds Functions (`FUNCTION LOAD`, then `FCALL`) as the
preferred, more manageable replacement for ad hoc `EVAL` scripts, since
Functions are named, persisted server-side objects rather than one-off
scripts identified only by a SHA hash.

## Pipelining vs transactions — a common confusion

Pipelining (sending many commands without waiting for each reply) is purely
a network-round-trip optimization and provides no atomicity — other clients'
commands can interleave with a pipeline's commands on the server. Only
`MULTI`/`EXEC` (or a Lua script/Function) guarantees atomic, uninterleaved
execution.
