# On-Prem SQL Server Extraction

## Prerequisites

- Self-Hosted Integration Runtime (SHIR) installed on a machine within the on-prem network, registered to your ADF instance.
- A SQL login with `db_datareader` permission on the source database.
- Firewall rule allowing outbound HTTPS (443) from the SHIR host to Azure.

## Sample watermark-based extraction query

Used by ADF's Copy Activity source query to pull only changed rows since the last successful run.

```sql
-- watermark_extract.sql
DECLARE @WatermarkStart DATETIME = ?; -- injected by ADF pipeline parameter
DECLARE @WatermarkEnd   DATETIME = ?;

SELECT
    OrderID,
    CustomerID,
    ProductID,
    OrderDate,
    Quantity,
    UnitPrice,
    ModifiedDate
FROM dbo.Sales
WHERE ModifiedDate > @WatermarkStart
  AND ModifiedDate <= @WatermarkEnd;
```

## Control table pattern

A metadata-driven control table lets one generic ADF pipeline extract many source tables:

```sql
CREATE TABLE dbo.PipelineControl (
    TableName        NVARCHAR(128),
    WatermarkColumn   NVARCHAR(128),
    LastWatermarkValue DATETIME,
    IsActive          BIT
);
```

ADF's Lookup Activity reads this table, then a ForEach activity iterates over each row, dynamically parameterizing the Copy Activity's source query and sink path.
