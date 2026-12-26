**English** | [Português](../pt-BR/adr/0001-contract-as-data.md)

# 0001: The contract is a file, and it drives the rules

**Status:** accepted; completed in version 2 | **Architect:** Sophie Pyxis

## Context

Rules were scattered through transformations, so nobody could say what the source had promised. Version 1 moved them to a file, but the code never read the section `rules`: changing `negative_amount` changed nothing.

## Decision

Columns, types, required fields, business rules and limits live in `src/beverage_lakehouse/contracts/sales.yml`. The code reads the file on every load and refuses a file that it cannot obey completely: an unknown rule, a misspelt limit or a type without a strict pattern stops the load.

## Options refused

- Checks written in each job: they drift apart.
- A quality platform: right for dozens of sources, too much for one.
- Ignoring unknown entries: a typing mistake would switch a rule off in silence.

## Consequences

- The owner of the source can review the contract.
- Three rules can be changed with one word each, and a test covers each of them.
- A new kind of rule still needs code. The contract chooses; it does not program.
- The file travels inside the package, so a normal install works.

## The sign that it is time to change

Several feeds need the same rules, or people outside the team must edit them. Then a contract standard or a registry pays off.

## Sources

- Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867)
- ISO/IEC 25012:2008. *Data quality model*. [Link](https://www.iso.org/standard/35736.html)
