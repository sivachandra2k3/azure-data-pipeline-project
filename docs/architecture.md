# Architecture & Design Notes

## 1. Source Extraction (On-Prem SQL Server)

- Data resides in an on-prem SQL Server instance.
- A **Self-Hosted Integration Runtime (SHIR)** installed on-prem allows Azure Data Factory to securely reach the on-prem network without exposing the SQL Server publicly.
- Extraction queries use watermark columns (e.g. `ModifiedDate`, `RowVersion`) to support incremental pulls where possible.

## 2. Orchestration — Azure Data Factory

- ADF pipelines handle schema mapping between the on-prem source and the Synapse target, including data-type conversions and column-name normalization.
- Pipelines are performance-optimized: partitioned copy activities, parallel copy where source supports it, and staged copy through Blob/ADLS to avoid slow direct writes into Synapse.
- Pipeline JSON templates are parameterized (table name, watermark column) so a single pipeline can be reused across many source tables via a metadata-driven "control table" pattern.

## 3. Landing Zone — ADLS Gen2 (Bronze)

- Raw files land untouched, partitioned by ingestion date (`/bronze/{source}/{yyyy}/{mm}/{dd}/`).
- No transformation happens here — this is the immutable "as received" copy, which supports reprocessing and auditability.

## 4. XML Ingestion Path (parallel pipeline)

- **Power Automate** flow runs on a daily schedule, pulling XML exports from a source system.
- **Windows Task Scheduler** triggers a companion on-prem script (PowerShell) that kicks off the flow / handles any local pre-processing and retry logic Power Automate can't do alone.
- Extracted XML is written to **Azure Blob Storage** with SAS-token or managed-identity secured access.
- **XSLT stylesheets** transform deeply nested XML into flat, tabular XML/CSV output, which is then picked up by the Bronze ingestion process.

## 5. Transformation — Azure Databricks (PySpark)

Medallion pattern:

- **Bronze → Silver**: schema enforcement, null/duplicate handling, type casting, business-key validation.
- **Silver → Gold**: dimensional modeling — building conformed dimension tables (e.g. `dim_customer`, `dim_product`, `dim_date`) and fact tables (e.g. `fact_sales`) using surrogate keys and SCD (slowly changing dimension) handling where needed.
- Delta Lake format is used at each layer for ACID transactions, time travel, and efficient merge/upsert operations.

## 6. Data Warehouse — Azure Synapse Analytics

- Gold layer Delta tables are exposed to Synapse via **SQL Serverless Pools** (`OPENROWSET` / external tables) — no data duplication required for read access.
- For higher-concurrency BI workloads, curated Gold tables can optionally be materialized into a **Dedicated SQL Pool**.
- **Incremental loads**: a daily job compares the max watermark already loaded in Synapse against the Gold layer and inserts only new/changed rows, rather than truncate-and-reload.

## 7. Reporting — Power BI

- Power BI connects directly to the Synapse Serverless SQL endpoint.
- DAX measures implement sales trend analysis (MoM/YoY growth), customer segmentation (RFM-style buckets), and top-line KPIs for exec dashboards.

## Why Medallion + Incremental Load?

| Approach | Benefit |
|---|---|
| Bronze (raw, immutable) | Full reprocessing capability; audit trail |
| Silver (cleansed) | Single source of truth for validated data |
| Gold (star schema) | BI-ready, fast to query, easy to model in Power BI |
| Incremental load | Lower compute cost, faster daily refresh, less storage churn |
