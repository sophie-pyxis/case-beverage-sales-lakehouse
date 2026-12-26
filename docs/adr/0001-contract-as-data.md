# 0001: The contract is a file, not code

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Rules were scattered through transformations, so nobody could say what the source had promised.

## Decision

Keep columns, types, required fields and the quarantine limit in `contracts/sales.yml`. Silver reads it at run time.

## Options refused

- Checks written in each job: they drift apart.
- A quality platform: right for dozens of sources, too much for one.

## Consequences

- The source owner can review the contract.
- Rules that compare columns still need code.

## Sources

- Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867)
- ISO/IEC 25012:2008. *Data quality model*. [Link](https://www.iso.org/standard/35736.html)
