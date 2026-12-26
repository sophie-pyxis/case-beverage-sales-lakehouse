-- Which months changed since the release before, and by how much?
-- Who runs it: reader.restated(), for anyone who already printed last week's report.
-- What it returns: one row per changed month. The table previous_sales_month is the older release.
--
--   agg_sales_month (new) + previous_sales_month (old) -> difference per month

-- The new numbers, by month.
with new as (select year_month, sum(net_sales) as net_sales from agg_sales_month group by year_month),
  -- The numbers that readers saw before.
  old as (select year_month, sum(net_sales) as net_sales from previous_sales_month group by year_month)
-- A month on one side only counts from zero.
select year_month, coalesce(old.net_sales, 0) as before, coalesce(new.net_sales, 0) as after,
  -- The difference is what a finance team asks about first.
  coalesce(new.net_sales, 0) - coalesce(old.net_sales, 0) as difference
-- FULL keeps new months and months that disappeared.
from new full join old using (year_month)
-- Months without a change are not news.
where new.net_sales is distinct from old.net_sales
-- In the order of the calendar.
order by year_month
