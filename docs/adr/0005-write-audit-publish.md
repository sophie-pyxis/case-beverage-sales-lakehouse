**English** | [Português](../pt-BR/adr/0005-write-audit-publish.md)

# 0005: Write, audit, publish

**Status:** accepted; supersedes [0004](0004-stop-the-release.md) | **Architect:** Sophie Pyxis

## Context

Twelve tables change in one load, but Delta Lake makes a commit atomic for one table only. A reader who opens two tables during a load can get two different days. A check after the writes cannot take the numbers back.

## Decision

A load adds new versions and tells nobody. The audit reads those versions back from storage. Then one commit on the table `release` points to one version of each table. A reader opens the pointer first and then exactly those versions. The pointer is replaced and not extended, so Delta refuses a load that began before another one was published.

## Options refused

- Staging folder and rename: object storage has no atomic rename of a folder.
- A catalogue with transactions over several tables: solves the same problem, and needs a server.
- Only the newest version of each table: this is the state that the tests show to be mixed.
- A lock during the load: readers would wait, and a dead job would keep the lock.

## Consequences

- A crash at any of the 13 writes leaves readers on the old release.
- Every release can be read again by its number, so a changed month can be explained.
- Readers must use the door: `open_release()`. Opening a folder skips the audit.
- A plain VACUUM keeps the newest files, which may belong to a refused load, and breaks the release. `clean()` protects the versions that the last releases use.

## The sign that it is time to change

Many teams read the tables with their own tools. Then a catalogue that publishes several tables together is worth its server.

## Sources

- Ufford, M. (2017). *Whoops, the numbers are wrong! Scaling data quality @ Netflix*. DataWorks Summit, San Jose. [Link](https://www.slideshare.net/MichelleFUfford/scaling-data-quality-netflix-76917740)
- Apache Iceberg. *Branching and tagging: audit branch*. Official documentation. [Link](https://iceberg.apache.org/docs/latest/branching/)
- Berenson, H. et al. (1995). A critique of ANSI SQL isolation levels. *SIGMOD '95*. [Link](https://doi.org/10.1145/223784.223785)
- Adya, A. (1999). *Weak consistency: a generalized theory and optimistic implementations for distributed transactions*. PhD thesis, Massachusetts Institute of Technology, MIT-LCS-TR-786. [Link](https://dspace.mit.edu/handle/1721.1/149899)
- delta-rs. *Managing a table: vacuum*. Official documentation. [Link](https://delta-io.github.io/delta-rs/latest/usage/managing-tables/)
