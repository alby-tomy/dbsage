# Azure Cosmos DB for NoSQL — Request Units (RU) and Throughput Modes

Source: https://learn.microsoft.com/en-us/azure/cosmos-db/request-units and
https://learn.microsoft.com/en-us/azure/cosmos-db/plan-manage-costs
Applies to: Azure Cosmos DB for NoSQL (RUs are shared across all Cosmos DB
APIs, but this document describes NoSQL API operation costs specifically)

## Why this is the genuine architecture-contrast document for Cosmos DB

Every other database in this knowledge base prices and throttles itself in
terms native to its own engine (connection counts, lock waits, disk IOPS)
that you mostly reason about only when something goes wrong. Cosmos DB makes
cost and capacity a **first-class, per-request, always-visible number**:
every single operation — a point read, a write, a query, even a stored
procedure execution — has an explicit Request Unit (RU) cost, returned to
the client on every response. There is no equivalent concept in PostgreSQL,
MySQL, MongoDB, or Redis: none of them meter individual operations in a
normalized unit that directly determines both your bill and whether the
next request succeeds.

## What an RU actually measures

One RU is defined as the cost of a point read (`GET` by id + partition key)
of a 1 KB item. Every other operation costs some multiple of that baseline:
larger items cost more, writes cost roughly 5-10x the equivalent read,
queries cost more RUs the more properties/indexes they must consult, and
stored procedures/triggers accumulate the RU cost of everything they do
internally. The exact RU charge for any request is returned in the
`x-ms-request-charge` response header (or the SDK's request-charge
property), so RU cost is measurable per-query during development, not just
estimated.

## Provisioning throughput

You do not simply "turn on" a Cosmos DB container — you provision (or opt
out of provisioning) RU/s capacity, chosen per mode:

- **Manual (standard) provisioned throughput** — you set a fixed RU/s
  (minimum 400 RU/s per container, or per database if throughput is shared
  across containers). Requests beyond that rate are throttled.
- **Autoscale provisioned throughput** — you set a maximum RU/s, and Cosmos
  DB automatically scales actual provisioned RU/s between roughly 10% of
  that maximum and the maximum itself based on real usage, billing for
  whatever the highest RU/s reached in each hour was. Removes the need to
  manually tune for variable/spiky load, at a somewhat higher per-RU price
  than manual provisioning at the same ceiling.
- **Serverless** — no RU/s provisioned in advance at all; you are billed
  only for the RUs each request actually consumes, with no capacity to
  reserve or forecast. Well suited to low, unpredictable, or bursty
  traffic; not available in every account/region configuration and has
  its own per-container storage/throughput ceilings distinct from the
  provisioned modes.

## Throttling (429 responses)

When incoming requests exceed the currently provisioned RU/s, Cosmos DB
returns HTTP 429 ("Too Many Requests") with a `x-ms-retry-after-ms` header
indicating how long to back off. Official SDKs retry 429s automatically by
default up to a configurable retry count/time budget; application code that
bypasses the SDK's retry policy (e.g. raw REST calls) must implement its own
backoff-and-retry handling, or bursts of legitimate traffic will surface as
hard failures instead of the throttling-then-recovery behavior Cosmos DB is
designed to produce.

## Practical implication

Where a PostgreSQL/MySQL performance problem is diagnosed with `EXPLAIN`
and query tuning, and a Redis performance problem is usually about memory
or blocking commands, a Cosmos DB performance problem is very often "this
operation costs more RU than expected" — diagnosed by reading the RU charge
per request and reducing it (narrower queries, point reads instead of
cross-partition queries, a tighter indexing policy) or by raising provisioned
RU/s, rather than by traditional index/lock tuning alone.
