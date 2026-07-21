# Redis 8.0 — Key Expiry and TTL

Source: https://redis.io/docs/latest/develop/using-commands/keyspace/ and
https://redis.io/docs/latest/commands/expire/
Applies to: Redis 8.0

## TTL is a first-class, per-key primitive

Unlike PostgreSQL or MySQL (no built-in row expiry at all) or MongoDB (TTL
only via a special index type on a date field, evaluated by a periodic
background task), Redis treats expiry as a core property of every key,
regardless of its value type (string, hash, list, set, sorted set — all of
them), set directly by command:

```
SET session:abc123 "user-data"
EXPIRE session:abc123 3600          -- expires in 3600 seconds
SET session:xyz "user-data" EX 3600 -- set + expiry in one command
SET cache:key "value" PX 500        -- milliseconds
EXPIREAT session:abc123 1735689600  -- expire at a Unix timestamp
PERSIST session:abc123              -- remove the expiry, make it permanent
TTL session:abc123                  -- seconds remaining (-1 = no expiry, -2 = key doesn't exist)
PTTL session:abc123                 -- milliseconds remaining
```

Since Redis 7.0, `EXPIRE`/`PEXPIRE`/`EXPIREAT` accept option flags: `NX`
(set expiry only if the key has none), `XX` (only if it already has one),
`GT`/`LT` (only if the new expiry is greater/less than the current one).

## SET's expiry-preserving options

A plain `SET` on an existing key clears any TTL that key had, unless you use:

```
SET session:abc123 "new-data" KEEPTTL   -- update value, preserve existing TTL
```

This is a common gotcha: code that does `SET` to refresh a cached value
without `KEEPTTL` silently makes that key permanent.

## How expiry is actually enforced

Redis does not scan the whole keyspace continuously. Expiration uses two
mechanisms together:

1. **Passive (lazy) expiration** — whenever a key is accessed, Redis first
   checks whether it has expired and, if so, deletes it and treats it as
   nonexistent, before doing anything else with the command.
2. **Active expiration** — a background cycle samples a set of keys with a
   TTL, several times per second, and deletes any that are found expired,
   iterating faster while it keeps finding expired keys. This keeps memory
   from being held indefinitely by expired keys that are never read again.

Because active expiration is probabilistic sampling, not an instant sweep,
an expired key can very briefly still be counted in memory/keyspace stats
(e.g. `DBSIZE`) before the active cycle or a read reaps it — client-visible
correctness (a `GET` on an expired key returns nil) is not affected.

## Replication and persistence interaction

On a replica, expired keys are not deleted independently — the replica
still returns nil for logically-expired keys to clients (masking the delay),
but the actual `DEL` is driven by the primary, which propagates an explicit
`DEL`/`UNLINK` to replicas and to the AOF when a key expires. This avoids
replicas and the primary disagreeing about what's expired due to clock
differences.

## Practical patterns

- Session storage: `SET key val EX <seconds>` is the standard idiom.
- Cache-with-refresh: use `KEEPTTL` when updating a value without resetting
  its expiry window; omit it deliberately when you want the access to reset
  the TTL (sliding expiration).
- TTL is not a substitute for eviction under memory pressure — see
  `maxmemory-policy` (e.g. `volatile-ttl`, `allkeys-lru`) for what happens
  when Redis is out of memory even with keys that have no TTL at all.
