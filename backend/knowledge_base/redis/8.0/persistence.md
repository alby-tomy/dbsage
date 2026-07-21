# Redis 8.0 — Persistence: RDB and AOF

Source: https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/
Applies to: Redis 8.0

## Why this is Redis's real architecture-contrast point

Redis is an in-memory data store first: the full dataset normally lives in
RAM, and persistence is a deliberate, configurable layer on top — the
inverse of PostgreSQL/MySQL/MongoDB, where durable on-disk storage is the
default and any in-memory caching is an optimization on top of that. This
single design choice is why Redis is fast (no disk round-trip on the read/
write path) and why persistence configuration is a meaningful decision
rather than a given.

## RDB (Redis Database) — point-in-time snapshots

RDB writes the entire dataset to a single compact binary file at a point in
time.

```
SAVE                 -- synchronous, blocks the server until done (avoid in production)
BGSAVE                -- forks a child process to write the snapshot; server keeps serving
```

Automatic snapshotting is configured with `save` rules in redis.conf, e.g.
`save 3600 1` (snapshot if at least 1 key changed in 3600s), stacked with
other thresholds like `save 300 100` and `save 60 10000` — Redis triggers a
BGSAVE when any rule's condition is met.

- **Pros**: a single compact file, fast to load on restart (faster than
  replaying an AOF), ideal for backups and disaster recovery.
- **Cons**: data loss window equal to the time since the last successful
  snapshot — a crash between snapshots loses everything written since. Also,
  BGSAVE's fork can cause latency spikes on datasets with heavy write volume
  during the fork (copy-on-write memory duplication) if the OS is memory-
  constrained.

## AOF (Append Only File) — write logging

AOF logs every write command (in RESP protocol format) as it happens,
appended to a file, replayed in order to reconstruct state on restart.

```
appendonly yes
appendfsync everysec   -- default: fsync once per second (bounds loss to ~1s)
appendfsync always     -- fsync every write: safest, meaningfully slower
appendfsync no         -- let the OS decide when to flush: fastest, least durable
```

Because the log grows without bound otherwise, Redis periodically rewrites
it into a compact equivalent form (`BGREWRITEAOF`, and automatically per
`auto-aof-rewrite-percentage`/`auto-aof-rewrite-min-size`) — this does not
replay every historical command, it serializes the current dataset into a
smaller set of commands (functionally: an RDB-preamble-plus-AOF-tail hybrid
file since Redis 7, controlled by `aof-use-rdb-preamble`).

- **Pros**: much smaller durability window (as low as ~1 command with
  `always`, ~1 second with `everysec`), human-readable-ish log for auditing.
- **Cons**: larger files than RDB pre-rewrite, slower restart (replaying a
  log is slower than loading a snapshot), and write-heavy workloads feel the
  fsync cost more directly than with RDB.

## Using both together (the common production choice)

RDB and AOF are not mutually exclusive — enabling both gives fast restarts
(load the RDB base) with a small durability window (replay the AOF tail
since that snapshot). This is the typical production default rather than
picking one exclusively.

## No persistence at all

Setting `save ""` and `appendonly no` runs Redis as pure cache: on restart or
crash, all data is gone. Valid when Redis is used only as a cache in front
of a durable system of record (e.g. fronting a PostgreSQL/MySQL database)
and repopulating on miss is acceptable.

## Contrast with the other three ingested databases

PostgreSQL and MySQL/InnoDB guarantee durability via write-ahead logging on
every commit by default (`synchronous_commit`/`innodb_flush_log_at_trx_commit
= 1`); MongoDB's replica-set majority write concern gives a comparable
guarantee. Redis's defaults (RDB snapshotting alone) do **not** give that
same commit-durability guarantee out of the box — achieving PostgreSQL-like
"a completed write is safe" durability in Redis specifically requires
`appendonly yes` with `appendfsync always`, and even then Redis is not
typically chosen as a system of record for data that cannot tolerate any
loss — it is far more commonly deployed as a cache or ephemeral-state store
in front of one.
