# Known Issues & Fixes Applied

This POC used the community Singer target
[`target-databricks`](https://github.com/prakharcode/target-databricks).
Several bugs and environment issues in that package had to be worked around
to get a successful, working sync. None of these reflect a Databricks
platform limitation — they're specific to this connector's code and its
interaction with a Windows + newer-Python environment.

These fixes were applied directly to the plugin's installed files inside
Meltano's generated `.meltano/` folder (not tracked in a working repo, since
that folder is machine-specific and regenerated on `meltano install`). Reapply
this checklist after `meltano install`, before the first `meltano run`.

---

## 1. Pin the plugin to Python 3.12

Meltano's installer may pick a newer system Python (e.g. 3.14) that doesn't
have pre-built wheels for this plugin's dependencies (`pyarrow`), causing a
build failure. Add a `python:` field to the loader in `meltano.yml`:

```yaml
loaders:
  - name: target-databricks
    python: C:/Path/To/Your/Python312/python.exe
```

## 2. Fix `pkg_resources` / `setuptools` version

`setuptools` v82+ (Feb 2026) removed `pkg_resources` entirely, which a
transitive dependency still imports at runtime. After `meltano install`:

```bash
uv pip install --python .meltano/loaders/target-databricks/venv/Scripts/python.exe "setuptools<81"
```

## 3. Fix NumPy / PyArrow ABI mismatch

The installed PyArrow build was compiled against NumPy 1.x, but NumPy 2.x got
installed as a transitive dependency, causing a binary incompatibility:

```bash
uv pip install --python .meltano/loaders/target-databricks/venv/Scripts/python.exe "numpy<2"
```

## 4. Remove the unsupported Spark session config

The connector hardcodes a `session_configuration` connect argument
(`spark.databricks.delta.schema.autoMerge.enabled`) on every connection.
Databricks Free Edition's Serverless SQL Warehouses reject arbitrary
session-level Spark config changes (a documented 2026 platform restriction
for serverless compute, unrelated to this POC specifically).

**Fix:** in `target_databricks/connector.py`, find the `create_engine` method
and remove the `connect_args={...}` block, leaving:
```python
engine = sqlalchemy.create_engine(
    self.get_sqlalchemy_url(),
    echo=False,
)
```

## 5. Bypass the AWS S3 staging requirement

The connector's default `bulk_insert_records` requires an AWS S3 bucket for
staging Parquet files before a `COPY INTO` — with no built-in config path to
skip this, even for a handful of rows. Reasonable design for large-volume
production loads, unnecessary overhead for a 10-row POC.

**Fix:** see [`patches/sinks_bulk_insert_patch.py`](patches/sinks_bulk_insert_patch.py)
for a direct-SQL-insert replacement that bypasses S3 entirely.

## 6. Fix the empty `CREATE TABLE` bug

This one is a genuine bug: the connector's `_get_create_table_statement`
method only added a column to the generated DDL if it was a primary key or
partition key. With no key properties defined on the stream, every column
was silently skipped — producing `CREATE TABLE ... ()`, a table with zero
columns, which then made every subsequent insert fail with
`UNRESOLVED_COLUMN`.

**Fix:** see [`patches/connector_create_table_patch.py`](patches/connector_create_table_patch.py)
for the corrected column loop that includes every property regardless of
key status.

---

## Why not fork the package instead?

For a fast POC, patching the installed copy directly was quicker than
maintaining a fork. For anything beyond a POC, the right move is either:
- Fork `target-databricks`, apply these fixes properly, and point `pip_url`
  at the fork, or
- Use `databricks-sql-connector` directly in a small custom script — avoids
  inheriting bugs from a third-party Singer target altogether, and for a
  handful of tables this is often less total code than wiring up Meltano.
