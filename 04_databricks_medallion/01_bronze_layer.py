# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer — Raw Ingestion
# MAGIC Reads raw Parquet/XML-derived files landed by ADF / Power Automate into ADLS Gen2,
# MAGIC and writes them into Delta tables as-is (no cleansing), partitioned by ingestion date.
# MAGIC No business logic here — Bronze is the immutable "as received" copy.

# COMMAND ----------

from pyspark.sql import functions as F

storage_account = "yourstorageaccount"
container = "datalake"
raw_path = f"abfss://raw@{storage_account}.dfs.core.windows.net/sales"
bronze_path = f"abfss://{container}@{storage_account}.dfs.core.windows.net/bronze/sales"

# COMMAND ----------

# MAGIC %md ### Read raw source files (Parquet copied by ADF, or flattened XML/CSV from XSLT step)

# COMMAND ----------

df_raw = (
    spark.read
    .option("header", True)
    .option("inferSchema", True)
    .parquet(raw_path)
)

df_bronze = (
    df_raw
    .withColumn("_ingestion_timestamp", F.current_timestamp())
    .withColumn("_ingestion_date", F.current_date())
    .withColumn("_source_file", F.input_file_name())
)

# COMMAND ----------

# MAGIC %md ### Write to Delta, partitioned by ingestion date

# COMMAND ----------

(
    df_bronze.write
    .format("delta")
    .mode("append")
    .partitionBy("_ingestion_date")
    .save(bronze_path)
)

spark.sql(f"""
    CREATE TABLE IF NOT EXISTS bronze.sales
    USING DELTA
    LOCATION '{bronze_path}'
""")

print(f"Bronze load complete: {df_bronze.count()} rows written to {bronze_path}")
