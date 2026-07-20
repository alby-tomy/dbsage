# MySQL 8.4 — Core CRUD Syntax

Source: https://dev.mysql.com/doc/refman/8.4/en/sql-data-manipulation-statements.html
Applies to: MySQL 8.4

## INSERT and AUTO_INCREMENT

```sql
INSERT INTO products (name, price) VALUES ('Cheese', 9.99);

-- Multi-row insert
INSERT INTO products (name, price) VALUES
  ('Bread', 1.99),
  ('Milk', 2.99);

-- Insert from a query
INSERT INTO products_archive SELECT * FROM products WHERE discontinued = 1;
```

Auto-incrementing keys use the `AUTO_INCREMENT` column attribute (one per
table, must be indexed — typically the primary key):

```sql
CREATE TABLE users (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE
);
INSERT INTO users (email) VALUES ('a@example.com');
SELECT LAST_INSERT_ID();  -- fetch the generated id (per-connection)
```

This is a genuine syntax difference from PostgreSQL, which uses
`GENERATED ... AS IDENTITY` (or the older `SERIAL`) plus
`INSERT ... RETURNING id` to fetch the key in one statement. MySQL has no
`RETURNING` clause — the generated key is retrieved separately via
`LAST_INSERT_ID()` (or the driver's insert-id API). AUTO_INCREMENT values may
have gaps (rolled-back inserts, `INSERT IGNORE`, the default interleaved lock
mode `innodb_autoinc_lock_mode=2`); do not assume gapless sequences.

## Upsert: INSERT ... ON DUPLICATE KEY UPDATE

```sql
-- Modern form (8.0.19+): row alias instead of the deprecated VALUES() function
INSERT INTO counters (id, value) VALUES (1, 1) AS new
ON DUPLICATE KEY UPDATE value = counters.value + new.value;

INSERT IGNORE INTO seen_urls (url) VALUES ('https://x');  -- skip duplicates
```

The duplicate check fires on any UNIQUE or PRIMARY KEY violation. Contrast
with PostgreSQL's `INSERT ... ON CONFLICT (col) DO UPDATE SET ... = EXCLUDED...`:
MySQL's version cannot target a specific constraint, and the excluded-row
alias is spelled differently (`AS new` row alias vs `EXCLUDED`). MySQL also
has `REPLACE INTO`, which is NOT an upsert — it deletes the conflicting row
and inserts a new one (firing delete triggers, re-firing AUTO_INCREMENT,
breaking foreign-key children with ON DELETE actions); prefer
ON DUPLICATE KEY UPDATE.

## SELECT

```sql
SELECT name, price FROM products WHERE price > 5 ORDER BY price DESC LIMIT 10;

SELECT o.id, c.name
FROM orders o
JOIN customers c ON c.id = o.customer_id
WHERE o.created_at >= NOW() - INTERVAL 7 DAY;

SELECT customer_id, COUNT(*), SUM(total)
FROM orders
GROUP BY customer_id
HAVING SUM(total) > 1000;
```

MySQL 8.0+ supports common table expressions (`WITH`, including RECURSIVE),
window functions, and `LIMIT n OFFSET m`. There is no FULL OUTER JOIN —
emulate with LEFT JOIN UNION RIGHT JOIN. `SELECT ... INTO OUTFILE` and
`LOAD DATA INFILE` are the bulk export/import pair (the analogue of
PostgreSQL's COPY), subject to `secure_file_priv`.

## UPDATE

```sql
UPDATE products SET price = price * 1.10 WHERE category = 'dairy';

-- Multi-table update (MySQL syntax)
UPDATE orders o
JOIN customers c ON c.id = o.customer_id
SET o.status = 'vip'
WHERE c.tier = 'gold';

-- Single-table UPDATE may use ORDER BY and LIMIT (no PostgreSQL equivalent)
UPDATE tasks SET claimed = 1 WHERE claimed = 0 ORDER BY created_at LIMIT 10;
```

## DELETE

```sql
DELETE FROM products WHERE discontinued = 1;

-- Multi-table delete
DELETE o FROM orders o
JOIN customers c ON c.id = o.customer_id
WHERE c.deleted = 1;

DELETE FROM sessions WHERE expires_at < NOW() ORDER BY expires_at LIMIT 1000;
```

`TRUNCATE TABLE` removes all rows quickly but is DDL: it implicitly commits,
cannot be rolled back, resets AUTO_INCREMENT, and bypasses DELETE triggers.

## Safe-update guardrails

With `sql_safe_updates=1` (on by default in some clients), UPDATE/DELETE
without a key-based WHERE or LIMIT is rejected — a guardrail against
accidental full-table modification.
