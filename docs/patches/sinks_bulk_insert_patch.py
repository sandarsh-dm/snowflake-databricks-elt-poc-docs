# Reference patch for target_databricks/sinks.py
#
# Replaces the S3-staging-based bulk_insert_records with a direct SQL
# INSERT, suitable for small POC volumes with no AWS account.
#
# Applied to (locally, not tracked in a repo):
#   .meltano/loaders/target-databricks/venv/Lib/site-packages/target_databricks/sinks.py
#
# Replace the ENTIRE bulk_insert_records method body with the code below
# (keep the original method signature line).

def bulk_insert_records(
    self,
    full_table_name: str,
    schema: dict,
    records,
) -> int | None:
    from sqlalchemy import text
    records = list(records)
    if not records:
        return 0
    columns = list(records[0].keys())
    col_list = ", ".join(columns)
    rows_sql = []
    for rec in records:
        vals = []
        for c in columns:
            v = rec[c]
            if v is None:
                vals.append("NULL")
            elif isinstance(v, (int, float)):
                vals.append(str(v))
            else:
                vals.append("'" + str(v).replace("'", "''") + "'")
        rows_sql.append("(" + ", ".join(vals) + ")")
    insert_sql = f"INSERT INTO {full_table_name} ({col_list}) VALUES " + ", ".join(rows_sql)
    with self.connector._engine.connect() as conn:
        conn.execute(text(insert_sql))
        conn.commit()
    return len(records)

# NOTE: builds SQL via string interpolation with manual quote-escaping.
# Fine for a controlled POC with known, small data. NOT safe as-is for
# untrusted input at scale — use parameterized queries or the S3/COPY INTO
# path for production volumes.
