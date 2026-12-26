-- The release gate: each SELECT is one check with a name, a verdict and the numbers behind it.
-- Who runs it: audit.run(), on tables read back from storage, never on those still in memory.
-- What it returns: rows of (check_name, passed, detail); one false verdict stops the release.
--
--   file count + 12 stored tables -> eight SELECTs -> audit.enforce() -> publish or stop

-- Name the three destinations once; several checks need them.
with fates as (
  -- Rows that count in the totals.
  select batch_id, _row, 'valid' as fate from silver_sales
  -- UNION ALL keeps repeats, because a row with two destinations is what we look for.
  union all select batch_id, _row, 'quarantine' from silver_quarantine
  -- Rows that another copy replaced.
  union all select batch_id, _row, 'duplicate' from silver_duplicates
-- Start from bronze and count the destinations of each row.
), per_row as (
  -- count(fate) is zero when the join finds nothing.
  select batch_id, _row, count(fate) as fates from bronze_sales left join fates using (batch_id, _row)
  -- One group per line of a file.
  group by all
-- The new batch alone, because its quality must not hide behind the history.
), new_groups as (
  -- The column is chosen in the contract; audit.py exposes it as `judged_group`.
  select judged_group, count(*) as rows, count(*) filter (where refused) as refused from new_rows group by all
-- Only groups that are large enough to judge.
), worst_group as (
  -- The highest share decides; the name breaks a tie, so the message is stable.
  select * from new_groups where rows >= getvariable('min_group_rows') order by refused / rows desc, judged_group limit 1
)

-- Check 1: the count of the file was made by another program, before the database saw it.
select 'every line of the file reached bronze' as check_name,
  -- Two independent counts must agree.
  getvariable('landed') = (select count(*) from new_rows) as passed,
  -- The message carries both numbers.
  format('{:,} in the file, {:,} in bronze', getvariable('landed'), (select count(*) from new_rows)) as detail
-- Check 2: no row is lost and no row is counted twice.
union all select 'every row has exactly one destination',
  -- The first test finds rows with none or two; the second finds destinations without a source row.
  (select count(*) from per_row where fates <> 1) = 0 and (select count(*) from fates anti join bronze_sales using (batch_id, _row)) = 0,
  -- Each number is counted in its own table; nothing is found by subtraction.
  format('{:,} = {:,} valid + {:,} quarantined + {:,} duplicates', (select count(*) from bronze_sales),
    -- The first two destinations.
    (select count(*) from silver_sales), (select count(*) from silver_quarantine),
    -- The third destination.
    (select count(*) from silver_duplicates))
-- Check 3: only this batch may be new; a refused batch must not slip in with the next one.
union all select 'the release holds the expected batches',
  -- Lists are sorted on both sides, so the order of loading does not matter.
  coalesce((select list(distinct batch_id order by batch_id) from bronze_sales), []) = getvariable('batches'),
  -- The number is enough for the message; the names are in bronze.
  format('number of batches: {:,}', (select count(distinct batch_id) from bronze_sales))
-- Check 4: a repeated sale would be paid twice in every report.
union all select 'one row per sale', (select count(*) = count(distinct sale_line_id) from fct_sales),
  -- Rows and distinct keys side by side.
  (select format('{:,} rows, {:,} sales', count(*), count(distinct sale_line_id)) from fct_sales)
-- Check 5: the same money in three tables, summed three times.
union all select 'amounts agree', s.total is not distinct from f.total and f.total is not distinct from a.total,
  -- IS NOT DISTINCT FROM treats two empty totals as equal, where = would give no answer.
  format('silver {:,.2f}, fact {:,.2f}, summary {:,.2f}', cast(coalesce(s.total, 0) as double),
    -- Only the text uses double; the comparison above is exact.
    cast(coalesce(f.total, 0) as double), cast(coalesce(a.total, 0) as double))
  -- One total per table.
  from (select sum(amount) as total from silver_sales) s, (select sum(amount) as total from fct_sales) f,
    -- The summary passed through four joins, so it is the most likely to differ.
    (select sum(net_sales) as total from agg_sales_month) a
-- Check 6: too many refused rows in the new batch.
union all select 'refused rows are under the limit', coalesce(sum(refused) / sum(rows), 0) <= getvariable('max_ratio'),
  -- The limit is printed too, so nobody has to open the contract to understand the alert.
  format('{:,} of {:,} rows, limit {:.0f}%', coalesce(sum(refused), 0), coalesce(sum(rows), 0), 100 * getvariable('max_ratio')) from new_groups
-- Check 7: the same limit inside each group, where a small region cannot hide.
union all select 'no group hides behind the total', coalesce(max(refused / rows), 0) <= getvariable('max_group_ratio'),
  -- The worst group is named, because that is who the operator has to call.
  coalesce(max(format('{}: {:,} of {:,} rows, limit {:.0f}%', judged_group, refused, rows, 100 * getvariable('max_group_ratio'))),
    -- A small batch may have no group to judge.
    'no group is large enough to judge') from worst_group
-- Check 8: two groups for one channel in one file would make the answer depend on luck.
union all select 'the channel reference agrees with itself', count(*) = 0, format('channels with two groups: {:,}', count(*))
  -- A contradiction is a name with more than one group inside a batch.
  from (select trim(channel) from bronze_channels group by batch_id, trim(channel) having count(distinct trim(channel_group)) > 1);
