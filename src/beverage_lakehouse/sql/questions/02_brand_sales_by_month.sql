-- How much did each brand sell per month, and how did it change?
-- Who runs it: reader.ask(), for the brand managers. It returns one row per brand and month.
--
--   agg_sales_month -> sum per brand and month -> compare with the month before

-- Add up regions and channels first.
with sales as (
  -- One total per brand and month.
  select brand, year_month, sum(net_sales) as net_sales from agg_sales_month
  -- Regions and channel groups disappear here.
  group by brand, year_month
-- The month before is found once and used by name.
), compared as (
  -- LAG looks one row back inside the same brand; the first month has no value.
  select *, lag(net_sales) over (partition by brand order by year_month) as before from sales
)
-- NULLIF gives an empty answer after a month of zero, where a division would fail.
select brand, year_month, net_sales, round(100 * (net_sales / nullif(before, 0) - 1), 1) as change_pct
-- One line per brand and month.
from compared
-- Months in order make the change easy to follow.
order by brand, year_month
