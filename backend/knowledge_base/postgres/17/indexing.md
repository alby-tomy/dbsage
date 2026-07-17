# PostgreSQL 17 — Indexes

Source: https://www.postgresql.org/docs/17/indexes.html (Chapter 11, Indexes)
Applies to: PostgreSQL 17

## Index basics and syntax

Indexes speed up row lookup at the cost of extra storage and write overhead —
every index on a table must be updated when the table is modified. The basic
syntax:

```sql
CREATE INDEX idx_orders_customer ON orders (customer_id);
DROP INDEX idx_orders_customer;
```

`CREATE INDEX CONCURRENTLY` builds an index without taking a lock that blocks
concurrent INSERT/UPDATE/DELETE on the table; it takes longer and requires more
total work, but is the standard choice on production tables.

## Index types

PostgreSQL provides several index types, each suited to different query
patterns:

- **B-tree** (default) — handles equality and range queries (`<`, `<=`, `=`,
  `>=`, `>`), `BETWEEN`, `IN`, `IS NULL`, and pattern matching anchored at the
  start (`LIKE 'abc%'`). Also supports `ORDER BY` without a separate sort. This
  is the right choice for the large majority of indexes.
- **Hash** — equality comparisons only (`=`).
- **GiST** — an infrastructure for many indexing strategies: geometric types,
  full-text search, range types, nearest-neighbor (`<->`) ordering.
- **SP-GiST** — space-partitioned trees for non-balanced data structures such as
  quadtrees and radix trees.
- **GIN** — inverted index for composite values where one item contains many
  keys: arrays (`@>`, `<@`), jsonb containment, full-text search.
- **BRIN** — block range index storing summaries of value ranges per block
  range; very small and effective for large tables whose rows correlate with
  physical order (e.g. append-only timestamp data).

## Multicolumn (composite) indexes

An index can cover up to 32 columns:

```sql
CREATE INDEX idx_orders_cust_date ON orders (customer_id, order_date);
```

For B-tree, the index is most efficient when there are constraints on the
leading (leftmost) columns. Equality constraints on leading columns plus a
range constraint on the first column without an equality constraint are used to
limit the index scan; constraints on later columns are checked in the index but
do not reduce the scanned portion. A composite index on `(a, b)` serves queries
on `a` alone and on `a AND b`, but is much less effective for queries on `b`
alone. Prefer a composite index over separate single-column indexes when queries
routinely filter or sort on the columns together.

## Partial, expression, and covering indexes

- **Partial index** — indexes only rows matching a predicate, reducing size and
  write overhead:

  ```sql
  CREATE INDEX idx_orders_open ON orders (order_date) WHERE status = 'open';
  ```

- **Expression index** — indexes a computed value; the query must use the same
  expression:

  ```sql
  CREATE INDEX idx_users_lower_email ON users (lower(email));
  ```

- **Covering index (INCLUDE)** — adds non-key payload columns so more queries
  can be answered by index-only scans:

  ```sql
  CREATE UNIQUE INDEX idx_orders_id_incl ON orders (id) INCLUDE (status, total);
  ```

Index-only scans also depend on the table's visibility map being current, which
is maintained by VACUUM.

## Unique indexes and constraints

`CREATE UNIQUE INDEX` enforces uniqueness of non-null values; declaring a UNIQUE
or PRIMARY KEY constraint automatically creates the corresponding unique B-tree
index. Only B-tree indexes can be declared unique.

## Maintenance

`REINDEX` rebuilds an index (e.g. after bloat); `REINDEX CONCURRENTLY` does so
without blocking writes. Use `pg_stat_user_indexes` and `EXPLAIN` to confirm an
index is actually used before keeping it — unused indexes still cost write
performance and storage.
