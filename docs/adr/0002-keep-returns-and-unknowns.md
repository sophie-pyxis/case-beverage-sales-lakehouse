**English** | [Português](../pt-BR/adr/0002-keep-returns-and-unknowns.md)

# 0002: Keep returns and unknown channels

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Negative amounts are returns. Some sales use a channel that the reference data does not have. An inner join and a filter `amount >= 0` would remove both and raise net sales.

## Decision

Keep returns, with a flag. Keep unknown channels under the group `unknown`. Quarantine only rows that cannot be read or that contradict the contract.

## Options refused

- Drop them: totals stop matching the source.
- Fail the run: one new channel would stop all reports.

## Consequences

- Net sales match the source.
- `unknown` stays visible until somebody completes the reference data, which is the point.
- The business can change both choices in the contract.

## The sign that it is time to change

The share of `unknown` grows from month to month. Then the reference data has no owner, and that is the problem to solve.

## Sources

- Kimball, R. and Ross, M. (2013). *The data warehouse toolkit*, 3rd ed. Wiley. [Link](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/books/data-warehouse-dw-toolkit/)
