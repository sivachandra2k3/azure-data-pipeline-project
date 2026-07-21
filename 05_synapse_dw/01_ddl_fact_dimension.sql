-- ============================================================
-- Synapse SQL Serverless: external tables over the Gold Delta layer
-- ============================================================

CREATE EXTERNAL DATA SOURCE GoldLakeSource
WITH (
    LOCATION = 'https://<storageaccount>.dfs.core.windows.net/datalake/gold'
);

CREATE EXTERNAL FILE FORMAT DeltaFormat
WITH (
    FORMAT_TYPE = DELTA
);

-- dim_customer
CREATE EXTERNAL TABLE dbo.dim_customer (
    customer_sk BIGINT,
    CustomerID  VARCHAR(20)
)
WITH (
    LOCATION = 'dim_customer',
    DATA_SOURCE = GoldLakeSource,
    FILE_FORMAT = DeltaFormat
);

-- dim_product
CREATE EXTERNAL TABLE dbo.dim_product (
    product_sk BIGINT,
    ProductID  VARCHAR(20)
)
WITH (
    LOCATION = 'dim_product',
    DATA_SOURCE = GoldLakeSource,
    FILE_FORMAT = DeltaFormat
);

-- dim_date
CREATE EXTERNAL TABLE dbo.dim_date (
    full_date   DATE,
    date_sk     INT,
    year        INT,
    month       INT,
    month_name  VARCHAR(20),
    quarter     INT,
    day_of_week VARCHAR(20)
)
WITH (
    LOCATION = 'dim_date',
    DATA_SOURCE = GoldLakeSource,
    FILE_FORMAT = DeltaFormat
);

-- fact_sales
CREATE EXTERNAL TABLE dbo.fact_sales (
    OrderID     BIGINT,
    customer_sk BIGINT,
    product_sk  BIGINT,
    date_sk     INT,
    Quantity    INT,
    UnitPrice   DECIMAL(10,2),
    line_total  DECIMAL(12,2)
)
WITH (
    LOCATION = 'fact_sales',
    DATA_SOURCE = GoldLakeSource,
    FILE_FORMAT = DeltaFormat
);
