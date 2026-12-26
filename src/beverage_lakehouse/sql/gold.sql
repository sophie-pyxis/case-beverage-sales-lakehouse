-- Gold: one fact, four dimensions and one monthly summary, built from silver.
-- Who runs it: pipeline.build_gold().
-- What it leaves: dim_date, dim_product, dim_channel, dim_region, fct_sales and agg_sales_month.
--
--   silver_sales + silver_channels -> dimensions -> fact -> summary (built from the fact)

-- A calendar without gaps, so a day without sales still appears in a report.
create table dim_date as
-- A whole number as key sorts and joins faster than a text.
select cast(strftime(day, '%Y%m%d') as integer) as date_key, cast(day as date) as sale_date,
  -- Parts of the date are stored once, so every report cuts months in the same way.
  year(day) as year, month(day) as month, strftime(day, '%Y-%m') as year_month
-- The contract limits the dates, so one typing mistake cannot create a million days.
from (select unnest(generate_series(min(sale_date), max(sale_date), interval 1 day)) as day from silver_sales);

-- One row per product, with its latest description.
create table dim_product as
-- A hash of the business code gives the same key on every rebuild; a counter would not.
select sha256(product_code) as product_key, product_code, brand, package
-- The description comes from the sales lines.
from silver_sales
-- The newest line wins; batch and line number make the choice repeatable.
qualify row_number() over (partition by product_code order by batch_id desc, sale_date desc, _row) = 1;

-- Every channel of the sales and of the reference file.
create table dim_channel as
-- A channel without a group stays visible as "unknown" until somebody completes the reference.
select sha256(channel) as channel_key, channel, coalesce(channel_group, 'unknown') as channel_group
-- UNION removes repeated names.
from (select channel from silver_sales union select channel from silver_channels)
-- LEFT keeps the channels that the reference does not know; an inner join would lose their money.
left join silver_channels using (channel);

-- One row per region.
create table dim_region as
-- The region has no other attributes yet; the table gives them a place.
select distinct sha256(region) as region_key, region from silver_sales;

-- One row per valid sale, the lowest level a report can reach.
create table fct_sales as
-- Keys are computed in the same way as in the dimensions, so no lookup is needed.
select sale_line_id, cast(strftime(sale_date, '%Y%m%d') as integer) as date_key,
  -- One hash per dimension.
  sha256(product_code) as product_key, sha256(channel) as channel_key, sha256(region) as region_key,
  -- The batch stays, so a changed number can be traced to a file.
  amount, is_return, batch_id
-- Silver already holds one row per sale.
from silver_sales;

-- The summary that most reports read.
create table agg_sales_month as
-- Returns are negative, so the sum is net sales.
select year_month, region, channel_group, brand, cast(sum(amount) as decimal(18, 2)) as net_sales,
  -- The number of lines shows whether a change comes from price or from volume.
  count(*) as sale_lines
-- Built from the fact, so a wrong join shows up as a different total in the audit.
from fct_sales join dim_date using (date_key) join dim_product using (product_key)
  -- Inner joins are safe only because the audit counts sales without a dimension row.
  join dim_channel using (channel_key) join dim_region using (region_key)
-- Every column that is not a sum.
group by all;
