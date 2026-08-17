# Reference patch for target_databricks/connector.py
#
# Fixes the CREATE TABLE column-list bug: the original code only added a
# column to the DDL if it was a primary key or partition key, so tables
# with no key_properties got created with zero columns.
#
# Applied to (locally, not tracked in a repo):
#   .meltano/loaders/target-databricks/venv/Lib/site-packages/target_databricks/connector.py
#
# Inside _get_create_table_statement(), the ORIGINAL buggy loop was:
#
#     for property_name, property_jsonschema in properties.items():
#         self.logger.info(property_name)
#         if property_name in primary_keys:
#             pk = f"{property_name} {self.to_sql_type(property_jsonschema)}"
#             column_specification_list.append(pk)
#         if partition_keys:
#             if property_name in partition_keys:
#                 partition = (property_name, self.to_sql_type(property_jsonschema))
#                 column_specification_list.append(partition)
#
# REPLACE it with:

for property_name, property_jsonschema in properties.items():
    self.logger.info(property_name)
    col_def = f"{property_name} {self.to_sql_type(property_jsonschema)}"
    column_specification_list.append(col_def)

# Every column in the stream's schema now gets included in the CREATE TABLE
# statement, regardless of primary/partition key status.
