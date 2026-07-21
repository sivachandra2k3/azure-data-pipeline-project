-- ============================================================
-- Incremental (delta) load of fact_sales into a materialized
-- Dedicated Pool table, refreshing only new/changed rows daily.
-- Assumes a watermark table tracks the last successfully loaded OrderID.
-- ============================================================

IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'LoadWatermark')
BEGIN
    CREATE TABLE dbo.LoadWatermark (
        TableName        VARCHAR(100) PRIMARY KEY,
        LastLoadedValue  BIGINT,
        LastLoadTimestamp DATETIME2 DEFAULT SYSUTCDATETIME()
    );
END
GO

CREATE OR ALTER PROCEDURE dbo.usp_IncrementalLoad_FactSales
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @LastWatermark BIGINT;

    SELECT @LastWatermark = LastLoadedValue
    FROM dbo.LoadWatermark
    WHERE TableName = 'fact_sales';

    IF @LastWatermark IS NULL
        SET @LastWatermark = 0;

    -- Insert only rows with OrderID greater than the last watermark
    INSERT INTO dbo.fact_sales_curated (OrderID, customer_sk, product_sk, date_sk, Quantity, UnitPrice, line_total)
    SELECT OrderID, customer_sk, product_sk, date_sk, Quantity, UnitPrice, line_total
    FROM dbo.fact_sales  -- external table pointing at Gold
    WHERE OrderID > @LastWatermark;

    DECLARE @NewWatermark BIGINT;
    SELECT @NewWatermark = MAX(OrderID) FROM dbo.fact_sales;

    IF EXISTS (SELECT 1 FROM dbo.LoadWatermark WHERE TableName = 'fact_sales')
        UPDATE dbo.LoadWatermark
        SET LastLoadedValue = @NewWatermark, LastLoadTimestamp = SYSUTCDATETIME()
        WHERE TableName = 'fact_sales';
    ELSE
        INSERT INTO dbo.LoadWatermark (TableName, LastLoadedValue)
        VALUES ('fact_sales', @NewWatermark);

    PRINT CONCAT('Incremental load complete. New watermark: ', @NewWatermark);
END
GO

-- Schedule this procedure via an ADF pipeline (Stored Procedure Activity)
-- on the same daily trigger as the Bronze/Silver/Gold Databricks jobs,
-- running after Gold has been refreshed.
