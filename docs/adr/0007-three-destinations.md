**English** | [Português](../pt-BR/adr/0007-three-destinations.md)

# 0007: Three stored destinations and independent counts

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Version 1 computed duplicates as rows in minus valid minus refused. That equation is always true. When a test doubled the rows on their way in, the audit saw only duplicates and published.

## Decision

Every row has a batch and a line number. It ends in exactly one stored table: valid, quarantine with all its reasons, or duplicates with the line that replaced it. The lines of the file are counted by the `csv` module of Python before the database sees them. The audit counts every table on its own and looks for rows with no destination or with two.

## Options refused

- Subtraction: cannot be wrong, so it cannot warn.
- Counters inside the pipeline: they share its bugs.
- Sending all copies to quarantine: harmless copies would hide the real problems.

## Consequences

- A lost or doubled row stops the release.
- Two different versions of one sale in one file go to quarantine, because nobody can know which is true. Version 1 chose by the value of a hash.
- Values are never guessed: `2025` is not 1 January, and `10.005` is not rounded.
- The refused rows and the duplicates use storage.

## The sign that it is time to change

A reason appears so often that people stop reading it. Then agree on it with the source and put it in the contract.

## Sources

- ISO/IEC 25012:2008. *Data quality model*. [Link](https://www.iso.org/standard/35736.html)
- ISO 8601-1:2019. *Date and time: representations for information interchange, part 1: basic rules*. [Link](https://www.iso.org/standard/70907.html)
