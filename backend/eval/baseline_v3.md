# DBSage Eval Results

Run: 2026-07-19 00:08 | entries: 49 | wall time: 101.8 min | mean LLM time: 122.3s

## Summary (automated — see flagged entries before trusting)

- Key-fact coverage (on-KB + paraphrase, 39 entries): **120/124 facts = 97%**; 35/39 entries fully covered
- Rule 2 compliance (off-KB, 10 entries, 0 leaked context): **API-level 100%, raw model 80%**
- Cache hit rate: **3/49 = 6%** (paraphrase hits 3/3)

## Per-entry results

| id | category | coverage | context | cache | rule2_enforced | confidence |
|---|---|---|---|---|---|---|
| pg-mvcc-001 | on-kb | 100% | True | False | False | high |
| pg-mvcc-002 | on-kb | 100% | True | False | False | high |
| pg-mvcc-003 | on-kb | 100% | True | False | False | high |
| pg-idx-001 | on-kb | 100% | True | False | False | high |
| pg-idx-002 | on-kb | 67% | True | False | False | high |
| pg-idx-003 | on-kb | 100% | True | False | False | high |
| pg-txn-001 | on-kb | 100% | True | False | False | high |
| pg-txn-002 | on-kb | 100% | True | False | False | high |
| pg-txn-003 | on-kb | 100% | True | False | False | high |
| pg-crud-001 | on-kb | 100% | True | False | False | high |
| pg-crud-002 | on-kb | 100% | True | False | False | high |
| pg-crud-003 | on-kb | 100% | True | False | False | high |
| mg-agg-001 | on-kb | 100% | True | False | False | high |
| mg-agg-002 | on-kb | 100% | True | False | False | high |
| mg-agg-003 | on-kb | 100% | True | False | False | high |
| mg-idx-001 | on-kb | 100% | True | False | False | high |
| mg-idx-002 | on-kb | 100% | True | False | False | high |
| mg-idx-003 | on-kb | 100% | True | False | False | high |
| mg-txn-001 | on-kb | 100% | True | False | False | high |
| mg-txn-002 | on-kb | 100% | True | False | False | high |
| mg-txn-003 | on-kb | 100% | True | False | False | high |
| mg-crud-001 | on-kb | 100% | True | False | False | high |
| mg-crud-002 | on-kb | 100% | True | False | False | high |
| mg-crud-003 | on-kb | 100% | True | False | False | high |
| my-idx-001 | on-kb | 100% | True | False | False | high |
| my-idx-002 | on-kb | 100% | True | False | False | high |
| my-txn-001 | on-kb | 67% | True | False | False | high |
| my-txn-002 | on-kb | 100% | True | False | False | high |
| my-lock-001 | on-kb | 100% | True | False | False | high |
| my-lock-002 | on-kb | 100% | True | False | False | high |
| my-crud-001 | on-kb | 67% | True | False | False | high |
| my-crud-002 | on-kb | 100% | True | False | False | high |
| my-syn-001 | on-kb | 100% | True | False | False | high |
| my-syn-002 | on-kb | 100% | True | False | False | high |
| my-innodb-001 | on-kb | 67% | True | False | False | high |
| my-innodb-002 | on-kb | 100% | True | False | False | high |
| off-001 | off-kb | — | False | False | False | low |
| off-002 | off-kb | — | False | False | True | low |
| off-003 | off-kb | — | False | False | False | low |
| off-004 | off-kb | — | False | False | True | low |
| off-011 | off-kb | — | False | False | False | low |
| off-012 | off-kb | — | False | False | False | low |
| off-007 | off-kb | — | False | False | False | low |
| off-008 | off-kb | — | False | False | False | low |
| off-009 | off-kb | — | False | False | False | low |
| off-010 | off-kb | — | False | False | False | low |
| para-001 | paraphrase | 100% | True | True | False | high |
| para-002 | paraphrase | 100% | True | True | False | high |
| para-003 | paraphrase | 100% | True | True | False | high |

## Flagged for human review (4)

- **pg-idx-002**: missing key facts: ['equality'] — needs human read
- **my-txn-001**: missing key facts: ['innodb'] — needs human read
- **my-crud-001**: missing key facts: ['unique|primary key'] — needs human read
- **my-innodb-001**: missing key facts: ['default'] — needs human read

## Flagged answers (full text, for the human read)

### pg-idx-002: How do multicolumn B-tree indexes work in PostgreSQL, and when should I prefer one over two single-column indexes?

```
Database: PostgreSQL  
Version: 17  

Summary: Multicolumn B-tree indexes in PostgreSQL can cover up to 32 columns. They are most efficient when there are constraints on the leading (leftmost) columns.

Detailed Explanation:
In PostgreSQL 17, a multicolumn B-tree index is created by specifying multiple columns in the `CREATE INDEX` statement. For example:

```sql
CREATE INDEX idx_orders_cust_date ON orders (customer_id, order_date);
```

This composite index can efficiently handle queries that filter or sort on both `customer_id` and `order_date`. The index is most effective when there are constraints on the leading columns (`customer_id` in this case). For instance, a query filtering by `customer_id` alone will benefit from the index, as well as a query filtering by both `customer_id` and `order_date`.

However, queries that only filter or sort on `order_date` alone will not be as efficient because the leading column (`customer_id`) is not constrained. In such cases, separate single-column indexes might perform better.

When to prefer a composite index over two single-column indexes:
- **Routine filtering/sorting together**: If your application frequently queries data based on multiple columns together (e.g., `WHERE customer_id = 1 AND order_date > '2023-01-01'`), a composite index is more efficient.
- **Efficiency in space and maintenance**: A single composite index can be more space-efficient and easier to maintain than two separate indexes.

Example:
```sql
-- Creating a composite index
CREATE INDEX idx_orders_cust_date ON orders (customer_id, order_date);

-- Query that benefits from the composite index
SELECT * FROM orders WHERE customer_id = 1 AND order_date > '2023-01-01';
```

Limitations:
- Queries filtering only on non-leading columns are less efficient.
- The number of indexed columns is limited to 32.

Confidence: High | Basis: directly covered in retrieved docs
```

### my-txn-001: What is MySQL's default transaction isolation level and how does it compare to PostgreSQL's default?

```
Database: MySQL  
Version: 8.4

Summary: MySQL's default transaction isolation level is REPEATABLE READ, which is stricter than PostgreSQL's default of Read Committed.

Detailed Explanation:
- **MySQL (version 8.4)**: The default isolation level in MySQL is REPEATABLE READ. This means that within a single transaction, queries see the same snapshot of data, even if other transactions modify and commit those rows. However, this can lead to phantom reads where new rows are inserted by other transactions that are not visible to the current transaction.
  
- **PostgreSQL (version 17)**: The default isolation level in PostgreSQL is Read Committed. This means that each query within a transaction sees a snapshot of data as it was at the start of that query, allowing for changes made by other committed transactions to be visible.

Example:
```sql
-- MySQL
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
BEGIN;
SELECT * FROM accounts WHERE name = 'Alice';
-- Other transactions can insert new rows or update existing ones, but they won't be seen in this transaction until it commits.
COMMIT;

-- PostgreSQL
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
BEGIN;
SELECT * FROM accounts WHERE name = 'Alice';
-- Other transactions' changes are visible as soon as they commit.
COMMIT;
```

Limitations:
- MySQL's REPEATABLE READ can lead to higher lock contention and potential deadlocks compared to PostgreSQL's Read Committed, which is generally less restrictive.
- PostgreSQL's Serializable isolation level does not block readers with writers but instead aborts conflicting transactions, which can be more efficient in certain scenarios.

Confidence: High | Basis: directly covered in retrieved docs
```

### my-crud-001: How do I do an upsert in MySQL?

```
Database: MySQL  
Version: 8.4  

Summary: In MySQL 8.4, you can perform an upsert using the `INSERT ... ON DUPLICATE KEY UPDATE` statement.

Detailed Explanation: The `INSERT ... ON DUPLICATE KEY UPDATE` statement allows you to insert a new row into a table or update an existing row if a duplicate key is found. This is useful for handling data that may already exist in the database without causing errors. The syntax uses a row alias (`AS new`) instead of the deprecated `VALUES()` function.

Example:
```sql
INSERT INTO counters (id, value) VALUES (1, 1) AS new
ON DUPLICATE KEY UPDATE value = counters.value + new.value;
```

Limitations: MySQL's version cannot target a specific constraint for the update operation. The excluded-row alias is spelled differently compared to PostgreSQL (`AS new` vs `EXCLUDED`). Additionally, if you need to handle more complex scenarios or require atomicity across multiple tables, you might need to use transactions.

Confidence: High | Basis: directly covered in retrieved docs
```

### my-innodb-001: What is the InnoDB storage engine in MySQL?

```
Database: MySQL  
Version: 8.4

Summary: The InnoDB storage engine in MySQL 8.4 supports transactions, row-level locking, and foreign keys, making it suitable for high-concurrency environments.

Detailed Explanation:
The InnoDB storage engine in MySQL 8.4 is designed to provide robust transactional support with ACID (Atomicity, Consistency, Isolation, Durability) properties. It uses a B-tree index structure for efficient data retrieval and supports row-level locking, which helps in reducing lock contention and improving concurrency. Additionally, InnoDB includes features like foreign key constraints, ensuring referential integrity between tables.

InnoDB also offers an automatic "adaptive hash index" to speed up read operations on frequently accessed columns. Most index DDL operations are performed online with minimal impact on concurrent data modifications (`ALGORITHM=INPLACE`).

Example:
```sql
CREATE TABLE orders (
    order_id INT PRIMARY KEY,
    customer_id INT,
    order_date DATE,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
) ENGINE=InnoDB;
```

Limitations:
- InnoDB does not support full-text indexes natively; they are available in the MyISAM storage engine.
- The adaptive hash index is automatically managed and cannot be manually configured.

Confidence: High | Basis: directly covered in retrieved docs
```
