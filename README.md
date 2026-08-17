# Snowflake → Databricks ELT POC — Learning Notes

**Type:** FDE learning / exploration documentation
**Outcome:** ✅ Successfully demonstrated end-to-end — 10 rows synced from
Snowflake into Databricks, full schema preserved, verified in both systems.

This repo is a documentation-only writeup of a working proof-of-concept ELT
pipeline built with [Meltano](https://meltano.com) (an open-source, Singer-spec
ELT orchestration framework). It captures the architecture, setup, and the
fixes that were required to get a community connector working — written up so
the next attempt (by you or anyone else) can go faster.

**Note:** this repo intentionally contains no credentials, no live pipeline
code, and no generated/runtime files — just markdown documentation and small
reference code snippets, safe to push anywhere.

---

## 1. What was proven

A config-driven ELT tool can move data from Snowflake to Databricks with
minimal custom code, authenticating to Snowflake via key-pair auth (works
cleanly even with MFA enforced on the account) and landing rows into a
Databricks Delta table via a Singer target.

**Result:** `tap-snowflake` extracted all 10 rows from a demo `CUSTOMERS`
table; `target-databricks` created the destination table with the correct
7-column schema in `main.poc_landing.customers` and inserted all rows
successfully.

---

## 2. Architecture

```
 Snowflake (source)          Meltano (orchestrator)          Databricks (target)
┌──────────────────┐        ┌────────────────────────┐      ┌─────────────────────┐
│ FDE_POC_DB        │        │ tap-snowflake (extract)  │      │ main.poc_landing     │
│  .POC_SCHEMA      │ -----> │ target-databricks (load) │ ---> │  .customers          │
│   .CUSTOMERS      │        │                          │      │                      │
└──────────────────┘        └────────────────────────┘      └─────────────────────┘
```

- **Extractor:** [`tap-snowflake`](https://github.com/MeltanoLabs/tap-snowflake) (MeltanoLabs, Singer-spec)
- **Loader:** [`target-databricks`](https://github.com/prakharcode/target-databricks) (community Singer target)
- **Orchestrator:** Meltano — ties both together, manages config via `.env`, single CLI command to run

---

## 3. Source: Snowflake

| Item | Value |
|---|---|
| Auth method | Key-pair (RSA) authentication |
| Database | `FDE_POC_DB` |
| Schema | `POC_SCHEMA` |
| Table | `CUSTOMERS` (10 rows, 7 columns) |
| Role | `SYSADMIN` |

### Why key-pair auth
The account had MFA (TOTP) enforced. Password-only auth is rejected by
Snowflake when MFA is required on a user, and a non-interactive pipeline can't
supply a live TOTP code on every run. Key-pair authentication is Snowflake's
supported non-interactive auth method for automation/service use — it's a
parallel auth path, not an MFA bypass.

**Setup steps:**
1. Generate an RSA key pair: `openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out snowflake_rsa_key.p8`
2. Extract the public key: `openssl rsa -in snowflake_rsa_key.p8 -pubout -out snowflake_rsa_key.pub`
3. Register the public key on the Snowflake user:
   ```sql
   ALTER USER <username> SET RSA_PUBLIC_KEY='<public key body, no headers, one line>';
   ```
4. Verify: `DESC USER <username>;` → confirm `RSA_PUBLIC_KEY_FP` is populated
5. Point the extractor config at the private key file path + passphrase

### Config gotcha worth knowing
`tap-snowflake`'s `tables` setting expects **`schema.table`** format, not the
fully-qualified `database.schema.table` — the database is supplied separately
via its own `database` config field. A three-part name produces a malformed
schema lookup.

---

## 4. Target: Databricks

| Item | Value |
|---|---|
| Workspace tier | Free Edition |
| Compute | Serverless SQL Warehouse |
| Catalog | `main` |
| Schema | `poc_landing` |
| Auth method | Personal access token |

### Prerequisites
- A running SQL Warehouse (Serverless is fine)
- A personal access token (Settings → Developer → Access Tokens)
- Target catalog + schema created ahead of time:
  ```sql
  CREATE CATALOG IF NOT EXISTS main;
  CREATE SCHEMA IF NOT EXISTS main.poc_landing;
  ```
- No AWS account needed (see fixes below — the default connector behavior
  assumes AWS S3 staging, which was bypassed for this POC's data volume)

---

## 5. Fixes required to get the community connector working

The `target-databricks` package needed several fixes before it worked
correctly. None of these reflect a Databricks platform limitation — they're
specific to this open-source connector's code and its interaction with a
Windows + newer-Python environment. Full details and copy-pasteable patches
are in [`docs/known-issues-and-fixes.md`](docs/known-issues-and-fixes.md).

Summary:
1. Pin the plugin's Python interpreter to 3.12 (avoids a `pyarrow` build
   failure against too-new a Python version)
2. Pin `setuptools<81` (newer versions removed `pkg_resources`, which a
   transitive dependency still imports)
3. Pin `numpy<2` (installed PyArrow build was compiled against NumPy 1.x)
4. Remove a hardcoded Spark session config the connector sets on every
   connection — Databricks Free Edition's Serverless SQL Warehouses reject
   arbitrary session-level Spark config changes
5. Bypass the connector's default AWS S3 staging path with a direct SQL
   insert (fine for POC-scale data; S3 staging is the right call at real
   volume)
6. Fix a genuine bug in the connector's `CREATE TABLE` generation — it only
   included primary/partition-key columns in the DDL, silently dropping every
   other column when no key was defined

---

## 6. Prerequisites checklist for next time

See [`docs/prerequisites.md`](docs/prerequisites.md) for the full pre-flight
checklist — Snowflake side, Databricks side, local environment, and the
explicit decisions to make up front (auth method, load strategy, tool choice)
before starting.

---

## 7. Recommendation for productionizing

This connector's patches are applied to locally-installed files, not
maintained in a fork — fine for a fast POC, not something to build on
directly. For next steps: either fork `target-databricks` with these fixes
applied properly, or use `databricks-sql-connector` directly in a small
custom script, which sidesteps inheriting bugs from a third-party Singer
target entirely. Snowflake-side setup (key-pair auth, `tap-snowflake` config)
is solid and reusable as-is.
