-- Which brand sells the least in each region? Equal brands are all returned.
-- Who runs it: reader.ask(), for the range review. It returns at least one brand per region.
--
--   agg_sales_month -> sum per region and brand -> rank from the bottom -> first place

-- Add up months and channels first.
with sales as (
  -- One total per region and brand.
  select region, brand, sum(net_sales) as net_sales from agg_sales_month
  -- Months and channel groups disappear here.
  group by region, brand
)
-- The total is shown, because "least" can still be a lot.
select region, brand, net_sales from sales
-- RANK keeps every brand of a tie; ROW_NUMBER would hide one at random.
qualify rank() over (partition by region order by net_sales) = 1
-- A fixed order for the report.
order by region, brand
