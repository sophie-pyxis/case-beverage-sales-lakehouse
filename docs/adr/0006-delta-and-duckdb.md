**English** | [Português](../pt-BR/adr/0006-delta-and-duckdb.md)

# 0006: Delta Lake and DuckDB, without Java

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Version 1 used Spark. On a computer without Java the first command ended in a stack trace, and the tests took 25 seconds for seven cases. The data is 20,100 rows.

## Decision

The `deltalake` package writes the open Delta format from Rust. DuckDB runs the SQL inside the Python process. Both install as ready-made packages on macOS, Linux and Windows for Python 3.12 to 3.15.

## Options refused

- Spark: right when one computer is not enough, and it needs Java. It is not kept as a second engine, because a path without tests is a promise without proof.
- Plain Parquet files: no versions, so there is nothing for a release to point to.
- Apache Iceberg: has audit branches of its own; in Python it needs a catalogue, one more thing to run.
- pandas: types and memory are weaker for exact money.

## Consequences

- The total of the first release equals the one of Spark, to the cent: 1,225,728.66.
- The runtime needs three packages.
- One computer is the limit for memory.
- The tables stay in an open format. Reading them with Spark should work and was not tested here.

## The sign that it is time to change

The rebuild misses its window even when only changed batches are merged. Then move the SQL to a cluster and keep the tables.

## Sources

- Armbrust, M. et al. (2020). Delta Lake: high-performance ACID table storage over cloud object stores. *Proceedings of the VLDB Endowment*, 13(12). [Link](https://doi.org/10.14778/3415478.3415560)
- Raasveldt, M. and Mühleisen, H. (2019). DuckDB: an embeddable analytical database. *SIGMOD '19*. [Link](https://doi.org/10.1145/3299869.3320212)
- Zaharia, M. (2014). *An architecture for fast and general data processing on large clusters*. PhD dissertation, University of California, Berkeley, UCB/EECS-2014-12. [Link](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2014/EECS-2014-12.html)
