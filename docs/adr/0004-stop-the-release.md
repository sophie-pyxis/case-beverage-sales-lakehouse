**English** | [Português](../pt-BR/adr/0004-stop-the-release.md)

# 0004: A failed check stops the release

**Status:** superseded by [0005](0005-write-audit-publish.md) | **Architect:** Sophie Pyxis

## Context

Reports can show numbers from a broken load before anyone sees the alert.

## Decision

Run eight checks after gold. Any failure raises an error.

## Options refused

- Warn only: warnings are ignored after a week.

## Consequences

- Somebody must be on call for the source.
- **The flaw:** the tables are already overwritten when the check fails. The process stops; the wrong number stays.

## The sign that it is time to change

It came with the first test that read the report after the alarm: it showed 150.00 where 100.00 was the last good total.

## Sources

- Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867)
