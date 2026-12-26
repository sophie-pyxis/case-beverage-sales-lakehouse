-- How much did each brand sell per month, and how did it change?
WITH sales AS (
  SELECT brand, year_month, SUM(net_sales) AS net_sales
  FROM agg_sales_month
  GROUP BY brand, year_month
)
SELECT
  brand,
  year_month,
  net_sales,
  ROUND(100 * (net_sales / LAG(net_sales) OVER (PARTITION BY brand ORDER BY year_month) - 1), 1)
    AS change_pct
FROM sales
ORDER BY brand, year_month
