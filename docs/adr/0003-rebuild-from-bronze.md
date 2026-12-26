# 0003: Rebuild silver and gold from bronze

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Files are sent again and late corrections arrive. Appending would count them twice.

## Decision

Bronze replaces only the partition of its batch. Silver and gold are rebuilt from all of bronze, and the newest batch wins per sale. Keys are hashes of the business key, so they are stable.

## Options refused

- Incremental MERGE: cheaper at volume, but needs a table format with transactions and tests for late data.

## Consequences

- Simple and repeatable.
- Cost grows with history. Move to Delta Lake and MERGE when a rebuild no longer fits its window.

## Sources

- Helland, P. (2012). Idempotence is not a medical condition. *Communications of the ACM*, 55(5). [Link](https://doi.org/10.1145/2160718.2160734)
- Armbrust, M. et al. (2020). Delta Lake: high-performance ACID table storage over cloud object stores. *Proceedings of the VLDB Endowment*, 13(12). [Link](https://doi.org/10.14778/3415478.3415560)
- Zaharia, M. (2013). *An architecture for fast and general data processing on large clusters*. PhD thesis, University of California, Berkeley. [Link](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2014/EECS-2014-12.html)
