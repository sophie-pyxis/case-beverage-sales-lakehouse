-- One row per channel, from all versions of the reference file.
-- Who runs it: pipeline.build_silver(), before the sales, because a rule may need this list.
-- What it leaves: the table silver_channels.
--
--   bronze_channels -> trim -> newest batch per channel -> silver_channels

-- The table is written to the lake and also used by the rule `unknown_channel`.
create table silver_channels as
-- Spaces around a name would make a known channel look unknown.
select trim(channel) as channel, trim(channel_group) as channel_group
-- Every batch brings the whole file again.
from bronze_channels
-- A line without a name cannot be joined to anything.
where trim(channel) <> ''
-- The newest batch wins; the line number settles a repeated name in one file.
qualify row_number() over (partition by trim(channel) order by batch_id desc, _row) = 1;
