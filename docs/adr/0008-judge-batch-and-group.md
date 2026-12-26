**English** | [Português](../pt-BR/adr/0008-judge-batch-and-group.md)

# 0008: Judge the batch and each group

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Version 1 divided all refused rows by all rows ever loaded. A batch with ten broken rows out of ten passed, because a thousand good rows were in the history. One region could be broken completely and stay under the total limit.

## Decision

The limit of 2% applies to the new batch alone. A second limit of 10% applies to each region of that batch. Groups under 50 rows are not judged. Column, limits and minimum size are in the contract.

## Options refused

- One limit for everything: the average hides the small group.
- The same limit for every group: small groups would raise false alarms.
- A statistical test per group: better with history, and harder to explain at three in the morning.

## Consequences

- In the study, 80 of 5,050 rows (1.6%) passes the first limit, and 80 of 603 rows in the north (13.3%) fails the second.
- The message names the group, so the operator knows whom to call.
- The numbers 10% and 50 are choices for this synthetic data, not a standard.

## The sign that it is time to change

The second limit raises false alarms, or a broken group under 50 rows gets through. Then set limits from the history of each group.

## Sources

- Race Disparity Unit, Cabinet Office (2020). *Ethnicity data: how similar or different are aggregated ethnic groups?* [Link](https://www.gov.uk/government/publications/ethnicity-data-how-similar-or-different-are-aggregated-ethnic-groups/ethnicity-data-how-similar-or-different-are-aggregated-ethnic-groups)
- Cochran, W. G. (1977). *Sampling techniques*, 3rd ed. Wiley. [Link](https://www.wiley-vch.de/en/areas-interest/mathematics-statistics/sampling-techniques-978-0-471-16240-7)
- Schelter, S., Lange, D., Schmidt, P., Celikel, M., Biessmann, F. and Grafberger, A. (2018). Automating large-scale data quality verification. *Proceedings of the VLDB Endowment*, 11(12). [Link](https://doi.org/10.14778/3229863.3229867)
