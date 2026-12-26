# 0004: A failed check stops the release

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Reports can show numbers from a broken load before anyone sees the alert.

## Decision

Run eight checks after gold. Any failure raises an error.

## Options refused

- Warn only: warnings are ignored after a week.

## Consequences

- Someone must be on call for the source.
- Tables are already written when the check fails. In production, write to a staging schema and swap after the checks.

## Sources

- Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867)
