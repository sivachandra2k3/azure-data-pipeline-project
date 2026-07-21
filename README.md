# Azure End-to-End Data Engineering Pipeline

A production-style reference implementation of a modern Azure data platform, built around the **Medallion Architecture** (Bronze → Silver → Gold) and demonstrating an on-prem-to-cloud migration into Azure Synapse Analytics, with automated XML ingestion and Power BI reporting on top.

This repository is structured as a **teaching/reference project** — each stage is isolated in its own folder with runnable sample code, so it can be walked through step by step in a classroom or demo setting.

## Architecture

```
On-Prem SQL Server
        │
        ▼
Azure Data Factory (orchestration, schema mapping)
        │
        ▼
Azure Data Lake Storage Gen2  (Raw / Bronze)
        │
        ▼
Azure Databricks (PySpark)
        │
        ▼
Silver Layer  (cleaned, conformed)
        │
        ▼
Gold Layer  (fact/dimension, business-ready)
        │
        ▼
Azure Synapse Analytics  (SQL Serverless Pools)
        │
        ▼
Power BI  (dashboards, DAX measures)
```

A second, parallel ingestion path handles semi-structured data:

```
External System (XML source)
        │
        ▼
Power Automate  (scheduled daily extraction)
        │
        ▼
Windows Task Scheduler  (trigger / orchestration on-prem)
        │
        ▼
Azure Blob Storage  (secure landing zone)
        │
        ▼
XSLT Transformation  (nested XML → tabular)
        │
        ▼
Bronze Layer (ADLS Gen2)
```

## Repository Structure

| Folder | Purpose |
|---|---|
| `01_source_extraction/` | On-prem SQL Server extraction notes & connection patterns |
| `02_adf_pipelines/` | Azure Data Factory pipeline/dataset/linked service JSON templates for schema-mapped migration into Synapse |
| `03_xslt_transformations/` | XSLT stylesheets that flatten nested XML into tabular structures, plus the Power Automate + Task Scheduler extraction setup |
| `04_databricks_medallion/` | PySpark notebooks implementing Bronze → Silver → Gold transformations |
| `05_synapse_dw/` | Fact/dimension DDL and incremental (daily delta) load SQL for Synapse |
| `06_powerbi_dax/` | DAX measures for sales trends, customer segmentation, and KPI reporting |
| `docs/` | Architecture notes and design decisions |

## Key Design Points

- **Schema-mapped migration**: ADF pipelines map on-prem SQL Server schemas to Synapse target tables with performance-optimized query design (partitioning, predicate pushdown).
- **Medallion Architecture**: Bronze holds raw/ingested data as-is; Silver applies cleansing, deduplication, and conformance; Gold produces star-schema fact/dimension tables ready for BI consumption.
- **Incremental loading**: Synapse tables refresh only with new/changed data daily (watermark-based), reducing compute cost and load time versus full reloads.
- **Serverless BI layer**: Power BI connects directly to Synapse SQL Serverless Pools (DirectQuery/Import hybrid), avoiding a separate semantic data copy where possible.
- **XML automation**: Power Automate + Task Scheduler run a fully automated daily extraction of XML data into Blob Storage, then XSLT restructures nested XML into flat tables for Bronze ingestion.

## Getting Started

1. Review `docs/architecture.md` for the full design rationale.
2. Deploy ADF resources using the templates in `02_adf_pipelines/`.
3. Import the notebooks in `04_databricks_medallion/` into an Azure Databricks workspace.
4. Run the Synapse DDL/incremental scripts in `05_synapse_dw/`.
5. Connect Power BI to your Synapse Serverless SQL endpoint and import the measures in `06_powerbi_dax/dax_measures.txt`.

## Tech Stack

Azure Data Factory · Azure Data Lake Storage Gen2 · Azure Databricks (PySpark) · Azure Synapse Analytics · Power BI · Power Automate · XSLT · Windows Task Scheduler
