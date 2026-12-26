-- Which brand sells the least in each region? Ties are all returned.
WITH sales AS (
  SELECT region, brand, SUM(net_sales) AS net_sales
  FROM agg_sales_month
  GROUP BY region, brand
)
SELECT region, brand, net_sales
FROM (
  SELECT *, RANK() OVER (PARTITION BY region ORDER BY net_sales) AS position
  FROM sales
)
WHERE position = 1
ORDER BY region, brand
