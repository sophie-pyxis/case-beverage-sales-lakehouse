-- Which three channel groups sell the most in each region?
-- Who runs it: reader.ask(), for the commercial team. It returns up to three places per region.
--
--   agg_sales_month -> sum per region and group -> rank -> first three places

-- Add up the months first, because the ranking is about the whole period.
with sales as (
  -- One total per region and group.
  select region, channel_group, sum(net_sales) as net_sales from agg_sales_month
  -- The summary has one row per month and brand, so it must be added up.
  group by region, channel_group
-- The ranking needs its own step, since a filter cannot see a window result directly.
), ranked as (
  -- DENSE_RANK gives equal totals the same place and leaves no gap after them.
  select *, dense_rank() over (partition by region order by net_sales desc) as position from sales
)
-- Only what the question asks for.
select region, position, channel_group, net_sales from ranked where position <= 3
-- The name breaks a tie, so the order is the same on every run.
order by region, position, channel_group
