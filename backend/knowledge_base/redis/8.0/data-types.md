# Redis 8.0 — Core Data Types

Source: https://redis.io/docs/latest/develop/data-types/
Applies to: Redis 8.0 (Open Source / Redis Community Edition)

## Why Redis is a different paradigm

Redis is a key-value store, not a relational or document database: every
piece of data is a value addressed by a string key, and the value's *type*
determines which commands can operate on it. There is no schema, no tables,
no query language (no SQL, no aggregation pipeline) — you cannot ask Redis
"find all keys where field X matches Y" without either designing an index
structure yourself (e.g. a Set or Sorted Set of matching keys) or using the
separate RediSearch module. Access is fundamentally different too: reads and
writes are commands against a specific key or keys, executed by a
single-threaded event loop per Redis process (the data-serving path is
single-threaded even though 6.0+ added I/O threading for network handling),
which is why individual Redis commands are effectively atomic.

## String

The simplest type — text or binary data up to 512MB.

```
SET user:1:name "Ada"
GET user:1:name
INCR page:views          -- atomic increment (creates as 0 first if unset)
INCRBY page:views 10
APPEND log:latest " more text"
SETRANGE user:1:bio 5 "new text"
```

Strings are also how Redis implements counters and simple caches. `MSET` /
`MGET` operate on multiple keys in one round trip.

## Hash

A map of field-value pairs stored under one key — the natural fit for an
object/record (contrast with a relational row or a MongoDB document, but
flat: hash field values cannot themselves be nested hashes).

```
HSET user:1 name "Ada" email "ada@example.com" logins 0
HGET user:1 name
HGETALL user:1
HINCRBY user:1 logins 1
HDEL user:1 email
```

## List

An ordered collection of strings, implemented as a linked structure —
efficient push/pop at both ends, but indexed access (`LINDEX`) is O(n) near
the middle. Common uses: queues, activity feeds, recent-items lists.

```
LPUSH queue:jobs "job1"
RPUSH queue:jobs "job2"
LPOP queue:jobs
BRPOP queue:jobs 5        -- blocking pop, waits up to 5s for an item
LRANGE queue:jobs 0 -1    -- full list, 0-indexed, -1 = last element
```

## Set

An unordered collection of unique strings, backed by a hash table —
O(1) membership tests and native set algebra.

```
SADD tags:post:1 "redis" "database" "nosql"
SISMEMBER tags:post:1 "redis"
SINTER tags:post:1 tags:post:2      -- intersection
SUNION tags:post:1 tags:post:2
SCARD tags:post:1                   -- cardinality
```

## Sorted Set (ZSet)

Like a Set, but every member has a floating-point score, and members are
kept ordered by score (ties broken lexicographically) — implemented with a
skip list + hash table, giving O(log n) inserts and O(log n + m) range
queries. The standard building block for leaderboards, rate limiters, and
priority queues.

```
ZADD leaderboard 100 "alice" 85 "bob"
ZINCRBY leaderboard 10 "bob"
ZRANGE leaderboard 0 -1 WITHSCORES        -- ascending by score
ZREVRANGE leaderboard 0 2                 -- top 3, descending
ZRANGEBYSCORE leaderboard 80 100
ZRANK leaderboard "bob"                   -- 0-based rank, ascending
```

## Other types (brief)

- **Stream** — an append-only log of field-value entries with auto-generated
  IDs, consumer groups for at-least-once delivery (`XADD`, `XREAD`,
  `XREADGROUP`) — Redis's message-queue/event-log primitive.
- **Bitmap** — bit-level operations on String values (`SETBIT`, `BITCOUNT`),
  compact for flags/boolean sets over large ID ranges.
- **HyperLogLog** — probabilistic cardinality estimation (`PFADD`, `PFCOUNT`)
  in ~12KB regardless of set size, with small (~0.81%) standard error —
  approximate by design, not exact counting.
- **Geospatial** — longitude/latitude indexing over a Sorted Set
  (`GEOADD`, `GEOSEARCH`).
- **JSON** (via the RedisJSON capability, bundled in Redis 8.0's default
  build) — native JSON document storage with path-based access
  (`JSON.SET`, `JSON.GET key $.field`), the closest thing to MongoDB-style
  documents Redis offers, but still accessed by a single key, not queried
  across a collection without a secondary index.

## Practical implication

Because there's no query language, "how do I find X" is a modeling question
in Redis, answered at write time: you maintain the indexes and access
patterns you'll need (e.g. a Set per tag, a Sorted Set per leaderboard) as
you write data, rather than issuing an ad-hoc query later.
