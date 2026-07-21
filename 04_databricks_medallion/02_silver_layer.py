# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer — Cleansed & Conformed
# MAGIC Applies schema enforcement, deduplication, null-handling, and type casting
# MAGIC to Bronze data. Output is a validated, conformed dataset — still row-level
# MAGIC (not yet dimensional), but trustworthy.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

storage_account = "yourstorageaccount"
container = "datalake"
bronze_path = f"abfss://{container}@{storage_account}.dfs.core.windows.net/bronze/sales"
silver_path = f"abfss://{container}@{storage_account}.dfs.core.windows.net/silver/sales"

# COMMAND ----------

df_bronze = spark.read.format("delta").load(bronze_path)

# COMMAND ----------

# MAGIC %md ### Schema enforcement & type casting

# COMMAND ----------

df_typed = (
    df_bronze
    .withColumn("OrderID", F.col("OrderID").cast("long"))
    .withColumn("CustomerID", F.col("CustomerID").cast("string"))
    .withColumn("ProductID", F.col("ProductID").cast("string"))
    .withColumn("Quantity", F.col("Quantity").cast("int"))
    .withColumn("UnitPrice", F.col("UnitPrice").cast("decimal(10,2)"))
    .withColumn("OrderDate", F.to_date("OrderDate", "yyyy-MM-dd"))
)

# COMMAND ----------

# MAGIC %md ### Null / business-rule validation
# MAGIC Drop rows missing required keys; flag (don't silently drop) rows with
# MAGIC suspicious values for review.

# COMMAND ----------

df_valid = df_typed.filter(
    F.col("OrderID").isNotNull() &
    F.col("CustomerID").isNotNull() &
    F.col("ProductID").isNotNull()
)

df_valid = df_valid.withColumn(
    "_quality_flag",
    F.when(F.col("Quantity") <= 0, "INVALID_QUANTITY")
     .when(F.col("UnitPrice") <= 0, "INVALID_PRICE")
     .otherwise("OK")
)

# COMMAND ----------

# MAGIC %md ### Deduplication
# MAGIC Keep the most recently ingested record per natural key (OrderID + ProductID).

# COMMAND ----------

dedup_window = Window.partitionBy("OrderID", "ProductID").orderBy(F.col("_ingestion_timestamp").desc())

df_silver = (
    df_valid
    .withColumn("_row_num", F.row_number().over(dedup_window))
    .filter(F.col("_row_num") == 1)
    .drop("_row_num")
)

# COMMAND ----------

# MAGIC %md ### Merge into Silver Delta table (upsert)

# COMMAND ----------

from delta.tables import DeltaTable

if DeltaTable.isDeltaTable(spark, silver_path):
    silver_table = DeltaTable.forPath(spark, silver_path)
    (
        silver_table.alias("t")
        .merge(df_silver.alias("s"), "t.OrderID = s.OrderID AND t.ProductID = s.ProductID")
        .whenMatchedUpdateAll()
        .whenNotMatchedInsertAll()
        .execute()
    )
else:
    df_silver.write.format("delta").mode("overwrite").save(silver_path)

spark.sql(f"""
    CREATE TABLE IF NOT EXISTS silver.sales
    USING DELTA
    LOCATION '{silver_path}'
""")

print(f"Silver load complete: {df_silver.count()} clean rows.")
