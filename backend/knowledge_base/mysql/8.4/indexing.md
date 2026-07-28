# MySQL 8.4 — Indexes (InnoDB)

Source: https://dev.mysql.com/doc/refman/8.4/en/optimization-indexes.html and
https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html
Applies to: MySQL 8.4 (InnoDB storage engine)

InnoDB, the default MySQL storage engine since 5.5, supports B-tree, FULLTEXT
(natively since 5.6 — not a MyISAM-only feature in current MySQL), spatial
(R-tree, since 5.7), and multi-valued indexes. See innodb-locking.md for
InnoDB's transaction/locking model.

## The clustered index — InnoDB's defining difference

Every InnoDB table is stored *as* a B-tree ordered by its primary key: the
clustered index. The primary key is not a separate structure pointing at rows
— the leaf nodes of the clustered index ARE the rows. Consequences:

- Primary-key lookups are the fastest access path (one B-tree descent, no
  extra hop).
- Every **secondary index** stores the primary-key value alongside its own
  key, and a secondary-index lookup that needs other columns does a second
  B-tree descent through the clustered index ("bookmark lookup"). Big primary
  keys therefore inflate every secondary index.
- Insert order matters: monotonically increasing keys (e.g. AUTO_INCREMENT)
  append to the right side of the tree; random keys (e.g. UUIDv4) cause page
  splits and fragmentation.

If a table has no primary key, InnoDB uses the first UNIQUE NOT NULL index,
or failing that generates a hidden 6-byte row ID. This contrasts with
PostgreSQL, where tables are heaps and all indexes (including the primary
key's) are secondary structures pointing at heap tuples.

## Index basics and syntax

```sql
CREATE INDEX idx_orders_customer ON orders (customer_id);
ALTER TABLE orders ADD INDEX idx_cust_date (customer_id, order_date);
DROP INDEX idx_orders_customer ON orders;
SHOW INDEX FROM orders;
```

InnoDB indexes are B-trees. (HASH indexes exist only for the MEMORY engine;
InnoDB has an internal, automatic "adaptive hash index" you don't manage.)
Most index DDL is online in InnoDB (`ALGORITHM=INPLACE`), allowing concurrent
DML during the build.

## Multicolumn indexes and the leftmost prefix rule

A composite index on `(a, b, c)` can serve queries filtering on `a`, on
`a AND b`, and on `a AND b AND c` — any *leftmost prefix* — but not `b` alone.
Equality on leading columns plus a range on the next column uses the index up
to and including the range column; columns after a range condition are not
used to narrow the scan. Same principle as PostgreSQL B-trees.

## MySQL-specific index features

- **Prefix indexes** — index only the first N characters/bytes of a string
  column: `CREATE INDEX idx_name ON products (name(10));`. Required for
  BLOB/TEXT columns, and useful to keep indexes small; the tradeoff is the
  index cannot serve as a covering index for that column and cannot support
  ORDER BY fully. PostgreSQL has no direct equivalent (it uses expression
  indexes instead).
- **Descending indexes** — real since MySQL 8.0 (`INDEX (col DESC)`); earlier
  versions parsed DESC but ignored it.
- **Invisible indexes** — `ALTER TABLE t ALTER INDEX i INVISIBLE;` keeps the
  index maintained but hidden from the optimizer, to test whether dropping it
  is safe.
- **Functional index parts** — since 8.0.13, index an expression:
  `CREATE INDEX idx_month ON orders ((MONTH(order_date)));` (note the double
  parentheses).
- **FULLTEXT** — natural-language and boolean text search on
  InnoDB CHAR/VARCHAR/TEXT columns (`MATCH(col) AGAINST('query')`).
- **SPATIAL** — R-tree indexes on geometry columns (SRID-typed, NOT NULL).
- **Multi-valued indexes** — since 8.0.17, index JSON arrays
  (`CAST(... AS ... ARRAY)`) for `MEMBER OF` / `JSON_CONTAINS` queries — the
  rough analogue of a PostgreSQL GIN index on jsonb, though far narrower in
  scope.

## Covering indexes and EXPLAIN

A query answered entirely from a secondary index (all needed columns are in
the index key + the implicit primary key) avoids the clustered-index hop —
EXPLAIN shows `Using index` in the Extra column. Other useful EXPLAIN
signals: `type: ref/range/index/ALL` (ALL = full table scan),
`Using filesort` (sort not satisfied by an index), `Using temporary`.
`EXPLAIN ANALYZE` (8.0.18+) executes the query and reports actual timing per
plan node, like PostgreSQL's EXPLAIN ANALYZE.

## Maintenance notes

- Index statistics are sampled (`innodb_stats_persistent_sample_pages`);
  `ANALYZE TABLE` refreshes them.
- Duplicate/unused indexes cost every write; find unused ones via
  `sys.schema_unused_indexes` or by making them invisible first.
