# PostgreSQL 17 — Core CRUD Syntax (INSERT, SELECT, UPDATE, DELETE, MERGE)

Source: https://www.postgresql.org/docs/17/dml.html and
https://www.postgresql.org/docs/17/sql-commands.html
Applies to: PostgreSQL 17

## INSERT

```sql
INSERT INTO products (name, price) VALUES ('Cheese', 9.99);

-- Multi-row insert
INSERT INTO products (name, price) VALUES
  ('Bread', 1.99),
  ('Milk', 2.99);

-- Insert from a query
INSERT INTO products_archive SELECT * FROM products WHERE discontinued;
```

`RETURNING` returns data from inserted rows, avoiding a follow-up SELECT —
commonly used to fetch a generated key:

```sql
INSERT INTO users (email) VALUES ('a@example.com') RETURNING id;
```

`ON CONFLICT` provides upsert behavior:

```sql
INSERT INTO counters (key, value) VALUES ('hits', 1)
ON CONFLICT (key) DO UPDATE SET value = counters.value + EXCLUDED.value;

INSERT INTO seen_urls (url) VALUES ('https://x') ON CONFLICT DO NOTHING;
```

For bulk-loading large amounts of data, `COPY table FROM 'file'` (or
`\copy` in psql) is much faster than repeated INSERTs.

## SELECT

```sql
SELECT name, price FROM products WHERE price > 5 ORDER BY price DESC LIMIT 10;

SELECT o.id, c.name
FROM orders o
JOIN customers c ON c.id = o.customer_id
WHERE o.created_at >= now() - interval '7 days';

SELECT customer_id, count(*), sum(total)
FROM orders
GROUP BY customer_id
HAVING sum(total) > 1000;
```

PostgreSQL supports the full SQL join family (INNER, LEFT/RIGHT/FULL OUTER,
CROSS, LATERAL), subqueries, common table expressions (`WITH`, including
recursive CTEs), window functions, and set operations (UNION/INTERSECT/EXCEPT).

## UPDATE

```sql
UPDATE products SET price = price * 1.10 WHERE category = 'dairy';

-- Update with values from another table
UPDATE orders o
SET status = 'vip'
FROM customers c
WHERE c.id = o.customer_id AND c.tier = 'gold';

-- Return the modified rows
UPDATE products SET price = 9.99 WHERE id = 42 RETURNING id, price;
```

An UPDATE without a WHERE clause updates every row in the table.

## DELETE

```sql
DELETE FROM products WHERE discontinued;

-- Delete using another table
DELETE FROM orders o USING customers c
WHERE c.id = o.customer_id AND c.deleted;

DELETE FROM sessions WHERE expires_at < now() RETURNING id;
```

`TRUNCATE table` removes all rows much faster than an unqualified DELETE, but
is DDL-like: it bypasses per-row triggers and reclaims storage immediately.

## MERGE

MERGE (available since PostgreSQL 15) conditionally inserts, updates, or
deletes rows based on a join with a source:

```sql
MERGE INTO customer_account ca
USING recent_transactions t ON t.customer_id = ca.customer_id
WHEN MATCHED THEN
  UPDATE SET balance = ca.balance + t.transaction_value
WHEN NOT MATCHED THEN
  INSERT (customer_id, balance) VALUES (t.customer_id, t.transaction_value);
```

PostgreSQL 17 extends MERGE with a `RETURNING` clause (including the
`merge_action()` function to report which action was taken per row) and the
`WHEN NOT MATCHED BY SOURCE` clause to act on target rows that have no match in
the source. These MERGE features are version-specific: `RETURNING` on MERGE and
`WHEN NOT MATCHED BY SOURCE` are new in 17 and not available in 16 or earlier.
