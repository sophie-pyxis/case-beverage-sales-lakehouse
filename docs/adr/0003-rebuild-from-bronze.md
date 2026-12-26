**English** | [Português](../pt-BR/adr/0003-rebuild-from-bronze.md)

# 0003: Rebuild silver and gold from bronze

**Status:** accepted; confirmed with measurements in version 2 | **Architect:** Sophie Pyxis

## Context

Files are sent again and late corrections arrive. Appending would count them twice.

## Decision

Bronze replaces only the partition of its batch. Silver and gold are rebuilt from all of bronze, and the newest batch wins per sale. A batch is named by its full date, because `2025-9-30` sorts after `2025-10-01`. If a refused load left its rows in bronze, the next load first restores the released version.

## Options refused

- Delta MERGE of the changed rows: cheaper at volume, but each late row, correction and refused batch needs its own path and its own tests.
- Appending only: simple, and wrong on the first repeated file.

## Consequences

- A repeated load gives the same rows in every table; a test compares them all.
- The order of arrival does not matter.
- The cost grows with the history: 2,010,000 rows took under 10 seconds on one laptop (`docs/timings.json`).
- All tables pass through memory.

## The sign that it is time to change

A full rebuild needs more than half of its time window, or the history no longer fits in memory. Measure it with `make measure`.

## Sources

- Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734)
- Armbrust, M. et al. (2020). Delta Lake: high-performance ACID table storage over cloud object stores. *Proceedings of the VLDB Endowment*, 13(12). [Link](https://doi.org/10.14778/3415478.3415560)
