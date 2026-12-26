# 0002: Keep returns and unknown channels

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Negative amounts are returns. Some sales use a channel missing from the reference data. An inner join and an `amount >= 0` filter would remove both and raise net sales.

## Decision

Keep returns with a flag. Keep unknown channels under the group `unknown`. Quarantine only rows that cannot be read.

## Options refused

- Drop them: totals stop matching the source.
- Fail the run: one new channel would stop all reports.

## Consequences

- Net sales match the source.
- `unknown` stays visible until someone fixes the reference data, which is the point.

## Sources

- Kimball, R. and Ross, M. (2013). *The data warehouse toolkit*, 3rd ed. Wiley.
