# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer — Dimensional Model (Fact & Dimension Tables)
# MAGIC Builds a star schema from Silver: `dim_customer`, `dim_product`, `dim_date`,
# MAGIC and `fact_sales`, with surrogate keys — ready for Synapse & Power BI.

# COMMAND ----------

from pyspark.sql import functions as F

storage_account = "yourstorageaccount"
container = "datalake"
silver_path = f"abfss://{container}@{storage_account}.dfs.core.windows.net/silver/sales"
gold_path = f"abfss://{container}@{storage_account}.dfs.core.windows.net/gold"

df_silver = spark.read.format("delta").load(silver_path)

# COMMAND ----------

# MAGIC %md ### dim_customer

# COMMAND ----------

dim_customer = (
    df_silver.select("CustomerID").distinct()
    .withColumn("customer_sk", F.monotonically_increasing_id())
)

(
    dim_customer.write.format("delta").mode("overwrite")
    .save(f"{gold_path}/dim_customer")
)
spark.sql(f"CREATE TABLE IF NOT EXISTS gold.dim_customer USING DELTA LOCATION '{gold_path}/dim_customer'")

# COMMAND ----------

# MAGIC %md ### dim_product

# COMMAND ----------

dim_product = (
    df_silver.select("ProductID").distinct()
    .withColumn("product_sk", F.monotonically_increasing_id())
)

(
    dim_product.write.format("delta").mode("overwrite")
    .save(f"{gold_path}/dim_product")
)
spark.sql(f"CREATE TABLE IF NOT EXISTS gold.dim_product USING DELTA LOCATION '{gold_path}/dim_product'")

# COMMAND ----------

# MAGIC %md ### dim_date

# COMMAND ----------

date_bounds = df_silver.agg(F.min("OrderDate").alias("min_d"), F.max("OrderDate").alias("max_d")).first()

dim_date = (
    spark.sql(f"SELECT explode(sequence(to_date('{date_bounds['min_d']}'), to_date('{date_bounds['max_d']}'), interval 1 day)) as full_date")
    .withColumn("date_sk", F.date_format("full_date", "yyyyMMdd").cast("int"))
    .withColumn("year", F.year("full_date"))
    .withColumn("month", F.month("full_date"))
    .withColumn("month_name", F.date_format("full_date", "MMMM"))
    .withColumn("quarter", F.quarter("full_date"))
    .withColumn("day_of_week", F.date_format("full_date", "EEEE"))
)

(
    dim_date.write.format("delta").mode("overwrite")
    .save(f"{gold_path}/dim_date")
)
spark.sql(f"CREATE TABLE IF NOT EXISTS gold.dim_date USING DELTA LOCATION '{gold_path}/dim_date'")

# COMMAND ----------

# MAGIC %md ### fact_sales
# MAGIC Joins Silver fact rows against the surrogate keys generated above.

# COMMAND ----------

fact_sales = (
    df_silver
    .join(dim_customer, "CustomerID", "left")
    .join(dim_product, "ProductID", "left")
    .withColumn("date_sk", F.date_format("OrderDate", "yyyyMMdd").cast("int"))
    .withColumn("line_total", F.col("Quantity") * F.col("UnitPrice"))
    .select(
        "OrderID", "customer_sk", "product_sk", "date_sk",
        "Quantity", "UnitPrice", "line_total"
    )
)

(
    fact_sales.write.format("delta").mode("overwrite")
    .save(f"{gold_path}/fact_sales")
)
spark.sql(f"CREATE TABLE IF NOT EXISTS gold.fact_sales USING DELTA LOCATION '{gold_path}/fact_sales'")

print(f"Gold layer built: {fact_sales.count()} fact rows, "
      f"{dim_customer.count()} customers, {dim_product.count()} products.")
