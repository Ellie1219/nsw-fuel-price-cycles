-- Monthly gap between Regional NSW and Greater Sydney pump prices, by fuel.
-- A widening gap while prices fall = regional stations passing on cuts more slowly.
WITH daily AS (
    SELECT date_trunc('month', date) AS month, fuel, region, AVG(price) AS avg_price
    FROM 'data/processed/daily_prices.parquet'
    WHERE fuel IN ('U91', 'E10', 'DL')
    GROUP BY 1, 2, 3
)
SELECT r.month,
       r.fuel,
       ROUND(s.avg_price, 1)               AS sydney,
       ROUND(r.avg_price, 1)               AS regional,
       ROUND(r.avg_price - s.avg_price, 1) AS regional_premium
FROM daily r
JOIN daily s ON s.month = r.month AND s.fuel = r.fuel AND s.region = 'Greater Sydney'
WHERE r.region = 'Regional NSW'
ORDER BY r.fuel, r.month;
