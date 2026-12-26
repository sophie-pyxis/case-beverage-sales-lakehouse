-- Silver: give every row of bronze exactly one destination: valid, quarantine or duplicate.
-- Who runs it: pipeline.build_silver(), after rules.judge_sql() has created the table `checked`.
-- What it leaves: silver_sales, silver_quarantine and silver_duplicates, ready to be written.
--
--   checked -> judged (copies that disagree) -> ranked (newest batch first) -> three tables

-- A temporary table, because three destinations read it and it must be computed once.
create temp table judged as
-- The two reasons for refusal end in the same list, so quarantine has one shape.
select * exclude (first_version, last_version) replace (
  -- A row that already has a reason keeps it; the clash is judged among readable rows only.
  case when len(reasons) = 0 and first_version <> last_version and getvariable('refuse_clash')
    -- Neither version is more believable than the other, so the source must decide.
    then ['sale_line_id: two different versions in one batch']
    -- Everything else keeps the reasons it had.
    else reasons end as reasons
-- The window looks at all copies of one sale inside one batch.
) from (
  -- The smallest and the largest content differ only when two versions exist.
  select *, min(content) filter (where len(reasons) = 0) over same as first_version,
    -- FILTER leaves unreadable copies out, since they already have their own reason.
    max(content) filter (where len(reasons) = 0) over same as last_version
  -- One row per row of bronze, with typed values and reasons.
  from checked
  -- Batches are separate here: a later batch may correct an earlier one.
  window same as (partition by batch_id, sale_key)
);

-- Rank the copies of each sale; the first one stays.
create temp table ranked as
-- The winner is named on every copy, so a duplicate can say who replaced it.
select *, row_number() over copies as place, first_value(batch_id) over copies as kept_batch_id,
  -- Batch and line number together point to one line of one file.
  first_value(_row) over copies as kept_row, first_value(content) over copies as kept_content
-- Refused rows do not compete, so a broken correction never removes a good sale.
from judged where len(reasons) = 0
-- The newest batch wins; the line number makes the choice the same on every run.
window copies as (partition by sale_key order by batch_id desc, _row);

-- Destination one: a single clean row per sale.
create table silver_sales as
-- Lineage columns stay, so any number can be followed back to a line of a file.
select sale_line_id, sale_date, product_code, brand, package, region, channel, amount,
  -- The flag lets a report separate returns without repeating the rule.
  amount < 0 as is_return, batch_id, _row
-- Only the winner of each sale.
from ranked where place = 1;

-- Destination two: copies that another row replaced. They are stored, not derived by subtraction.
create table silver_duplicates as
-- The sale, the line that lost and the line that won.
select sale_line_id, batch_id, _row, kept_batch_id, kept_row,
  -- A harmless copy and a real correction need different attention.
  case when content = kept_content then 'same content' else 'replaced by another version' end as relation
-- Everyone except the winner.
from ranked where place > 1;

-- Destination three: rows that broke the contract, as the source wrote them.
create table silver_quarantine as
-- Raw text is kept, because a typed column would hide what was wrong.
select raw_sale_line_id as sale_line_id, raw_sale_date as sale_date, raw_product_code as product_code,
  -- The same order of columns as in the file, which helps the source team.
  raw_brand as brand, raw_package as package, raw_region as region, raw_channel as channel,
  -- Every reason travels with the row.
  raw_amount as amount, reasons, batch_id, _row
-- Any reason at all is enough to be set aside.
from judged where len(reasons) > 0;
