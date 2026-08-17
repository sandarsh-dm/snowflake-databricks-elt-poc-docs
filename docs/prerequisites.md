# Prerequisites Checklist — Snowflake → Databricks ELT POC

## Snowflake (source) prerequisites

- [ ] Snowflake user with `SELECT` on the source table, `USAGE` on database/schema/warehouse
- [ ] A warehouse to run queries against (existing org warehouse is fine)
- [ ] **Check MFA status first**: `DESC USER <username>;` → look at `HAS_MFA`.
      If true, plan for key-pair auth from the start.
- [ ] If using key-pair auth: `ACCOUNTADMIN` (or delegated rights) to run
      `ALTER USER ... SET RSA_PUBLIC_KEY=...`
- [ ] Exact source table identified: database, schema, table name

## Databricks (target) prerequisites

- [ ] A workspace (Free Edition is sufficient for a POC)
- [ ] A running SQL Warehouse — note its **HTTP Path** from Connection Details
- [ ] A personal access token (Settings → Developer → Access Tokens)
- [ ] Target catalog and schema created ahead of time:
      ```sql
      CREATE CATALOG IF NOT EXISTS main;
      CREATE SCHEMA IF NOT EXISTS main.poc_landing;
      ```
- [ ] Decide load strategy up front:
      - Staged bulk load via S3 → needs an AWS account, bucket, IAM credentials
      - Direct insert (e.g. via `databricks-sql-connector`) → no AWS needed,
        simpler for small POC volumes

## Local environment prerequisites

- [ ] Python 3.10–3.12 installed, and know exactly which path it's at
      (`where python` on Windows) — multiple Python versions on one machine
      is a common source of friction
- [ ] git + a terminal (Git Bash on Windows works well once selected as the
      default shell in VS Code)
- [ ] On Windows: expect `.venv/Scripts/` instead of `.venv/bin/`, and expect
      some Linux/Mac-authored setup scripts to need small path edits

## Decision points to make explicitly up front

1. **Auth method for Snowflake** — password (only works without MFA) vs.
   key-pair (works either way, standard for automation)
2. **Load strategy for Databricks** — staged bulk load (needs S3/blob
   storage) vs. direct insert (simpler, fine for small data)
3. **Tool choice** — Meltano/Singer ecosystem (declarative, but inherits
   whatever bugs a community connector has) vs. a small custom script using
   each platform's native Python SDK (more code, full control)
