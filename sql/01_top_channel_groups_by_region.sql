-- Which three channel groups sell the most in each region?
WITH sales AS (
  SELECT region, channel_group, SUM(net_sales) AS net_sales
  FROM agg_sales_month
  GROUP BY region, channel_group
)
SELECT region, position, channel_group, net_sales
FROM (
  SELECT *, DENSE_RANK() OVER (PARTITION BY region ORDER BY net_sales DESC) AS position
  FROM sales
)
WHERE position <= 3
ORDER BY region, position, channel_group
