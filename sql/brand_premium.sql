-- Brand premium within the same postcode on the same day (Greater Sydney, U91).
-- Run with DuckDB from the repo root:  duckdb < sql/brand_premium.sql
WITH u91 AS (
    SELECT date, station_id, brand, brand_group, postcode, price
    FROM 'data/processed/daily_prices.parquet'
    WHERE fuel = 'U91' AND region = 'Greater Sydney'
),
with_local_avg AS (
    SELECT *,
           AVG(price)  OVER (PARTITION BY date, postcode) AS postcode_avg,
           COUNT(*)    OVER (PARTITION BY date, postcode) AS postcode_stations
    FROM u91
)
SELECT brand,
       brand_group,
       COUNT(DISTINCT station_id)                 AS stations,
       ROUND(AVG(price - postcode_avg), 1)        AS premium_c_per_l,
       ROUND(AVG(CASE WHEN price <= postcode_avg THEN 1 ELSE 0 END) * 100, 0)
                                                  AS pct_days_at_or_below_local_avg
FROM with_local_avg
WHERE postcode_stations >= 3
GROUP BY brand, brand_group
HAVING COUNT(DISTINCT station_id) >= 10
ORDER BY premium_c_per_l;
