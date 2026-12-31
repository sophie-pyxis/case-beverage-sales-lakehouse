**English** | [Português](README.pt-BR.md)

![Bottles pass a lit gate and leave on three lanes beside a lake](docs/img/hero.svg)

# Beverage sales lakehouse

A small lakehouse where a reader sees a whole, checked load, or the previous one. Never something between.

<!-- portfolio:top -->
[![Interactive page](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/interactive-page.svg)](https://sophie-pyxis.github.io/case-beverage-sales-lakehouse/)
[![Em português](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/em-portugues.svg)](https://sophie-pyxis.github.io/case-beverage-sales-lakehouse/pt/)
[![Tests](https://img.shields.io/github/actions/workflow/status/sophie-pyxis/case-beverage-sales-lakehouse/ci.yml?branch=main&style=for-the-badge&label=tests&labelColor=0b0a09)](https://github.com/sophie-pyxis/case-beverage-sales-lakehouse/actions/workflows/ci.yml)
[![MIT licence](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/mit-licence.svg)](LICENSE)

<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">
<!-- /portfolio:top -->

> **Mentoring case study.** Inspired by hiring challenges I have taken and by processes I have run, in the beverage sector. Rewritten from scratch with synthetic data and not affiliated with any company. I have 12+ years in data, including research, and have led and hired data teams.

> **Why this repository was rebuilt.** It replaces an earlier version of mine. In 2026 I rebuilt the architecture, code, tests and documentation with the standards I learned in practice and now teach as a mentor. The result is a case to study, present and discuss.

**[Open the interactive page](https://sophie-pyxis.github.io/case-beverage-sales-lakehouse/)**: break a batch yourself and watch what the report shows at each moment.

## The problem in one minute

A sales file arrives every day. It has copies, missing amounts, impossible dates, new channels and late rows. Two things make a report wrong without anybody noticing:

1. **The check runs too late.** The tables are overwritten first and checked afterwards. When the alarm rings, the wrong total is already in the report.
2. **The accounting always balances.** If duplicates are "whatever is left over", a lost row looks like a duplicate.

Version 1 of this repository had both faults. Version 2 writes every load out of sight, audits what is on disk, and publishes with one commit.

![After the same alarm, one report shows an incomplete total and the other shows the last good one](docs/img/alarm.svg)

## Run it

You need Python 3.12 or newer. No cloud account, no Docker, no Java, no key. The first run downloads the Python packages.

```sh
make up        # generate a batch, load it, audit it, publish it, answer three questions
```

Without `make`, on any system, Windows included:

```sh
python3 tasks.py up
```

| Command | What it does |
|---|---|
| `python3 tasks.py up` | The whole tour, in the folder `var` |
| `python3 tasks.py s3` | The same tour on an emulated Amazon S3 |
| `python3 tasks.py azure` | The same tour on an emulated Azure Blob; needs Node.js |
| `python3 tasks.py demo` | The study: a good, a broken and a repaired batch |
| `python3 tasks.py measure` | Time at three sizes, and a race between readers and loads |
| `python3 tasks.py test` | All tests |
| `python3 tasks.py lint` | Style, types, and an explanation for every line |
| `python3 tasks.py docs` | Figures and page, in both languages |

## How it works

![Twelve tables get a new version, and one more commit decides whether readers see them](docs/img/parts.svg)

Delta Lake keeps every version of a table. A small table called `release` says which version of each table belongs together. A load adds twelve new versions, and nobody sees them. When the audit agrees, one commit changes the pointer.

![All 20,100 rows have exactly one destination](docs/img/rows.svg)

## Decisions

| Record | Decision | Why |
|---|---|---|
| [0001](docs/adr/0001-contract-as-data.md) | The contract drives the rules | A rule can change without a change in the code |
| [0002](docs/adr/0002-keep-returns-and-unknowns.md) | Keep returns and unknown channels | Dropping them hides money |
| [0003](docs/adr/0003-rebuild-from-bronze.md) | Rebuild silver and gold from bronze | A repeated load changes nothing |
| [0004](docs/adr/0004-stop-the-release.md) | Stop the release when a check fails | Replaced by 0005: it stopped too late |
| [0005](docs/adr/0005-write-audit-publish.md) | Write, audit, publish | Readers must not see what nobody has checked |
| [0006](docs/adr/0006-delta-and-duckdb.md) | Delta Lake and DuckDB, without Java | The case must run anywhere with one command |
| [0007](docs/adr/0007-three-destinations.md) | Three stored destinations, independent counts | A subtraction always balances |
| [0008](docs/adr/0008-judge-batch-and-group.md) | Judge the batch and each region | Averages hide small groups |
| [0009](docs/adr/0009-emulators-only.md) | Emulated cloud storage only | No account can be touched by accident |

## Results

`make demo` repeats the first seven rows on any computer. The last two depend on the computer: they come from `make measure` on macOS, Apple silicon, Python 3.15.

<!-- results -->
| Measure | Value |
|---|---|
| Rows in = valid + quarantined + duplicates | 20,100 = 19,900 + 100 + 100 |
| Net sales of release 1, equal in silver, fact and summary | 1,225,728.66 |
| After the alarm, by the release | 1,225,728.66 |
| After the alarm, by the newest files | 1,529,274.20 |
| Refused rows / rows: whole batch; north | 80 / 5,050; 80 / 603 |
| Net sales of release 2, after the repair | 1,534,543.53 |
| Months already reported that changed in release 2 | 6 |
| Mixed reads / reads during 20 loads: release; newest files | 0 / 244; 5 / 487 |
| One load of 20,100; 201,000; 2,010,000 rows | 0.26 s; 0.97 s; 6.67 s |
<!-- results -->

The total of release 1 is the same as the one version 1 computed with Spark, to the cent.

## Limits

- The release protects only readers who open it. Whoever opens the folder of a table sees data that no audit has approved.
- S3 and Azure Blob are emulated. Permissions, limits, latency and cost of a real cloud were not tested.
- The files in [`infra/aws`](infra/aws/main.tf) were validated with OpenTofu and **never applied**.
- Silver and gold are rebuilt in memory on every load, so the history must fit on one computer.
- A line with a missing or an extra comma stops the whole file. It does not go to quarantine.
- A product keeps only its latest description. If its history matters, `dim_product` needs versions.

## Read the code in this order

1. [`contracts/sales.yml`](src/beverage_lakehouse/contracts/sales.yml): what the source promises and what the business decided.
2. [`pipeline.py`](src/beverage_lakehouse/pipeline.py): the order of the steps, which is the design.
3. [`rules.py`](src/beverage_lakehouse/rules.py) and [`silver.sql`](src/beverage_lakehouse/sql/silver.sql): one destination for each row.
4. [`audit.sql`](src/beverage_lakehouse/sql/audit.sql): the gate.
5. [`release.py`](src/beverage_lakehouse/release.py) and [`store.py`](src/beverage_lakehouse/store.py): the pointer and the versions.
6. [`test_publication.py`](tests/test_publication.py): thirteen crashes, four rivals and a reader that never stops.

## Study it

| Document | For |
|---|---|
| [Architecture](docs/architecture.md) | Views by reader, quality attributes with evidence, the way to a real cloud |
| [Decisions](docs/adr) | Context, choice, refused options, and the sign that it is time to change |
| [Mentoring guide](docs/mentoring.md) | Questions for a senior, a principal engineer and a principal architect, and the same ideas in other repositories |
| [Sources](docs/references.md) | Papers, theses, standards and official documentation, each one opened |

<!-- portfolio:bottom -->
<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">

## More from this portfolio

<table><tr>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/azure-architecture-reference"><img src="https://raw.githubusercontent.com/sophie-pyxis/azure-architecture-reference/main/docs/img/hero.svg" width="100%" alt="Four floating islands, one per architecture; the harbour goes dark and comes back"></a><br><b><a href="https://github.com/sophie-pyxis/azure-architecture-reference">Azure reference architectures</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-deforestation-monitoring"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-deforestation-monitoring/main/docs/img/hero.svg" width="100%" alt="A satellite scans the edge of a clearing in a forest at night"></a><br><b><a href="https://github.com/sophie-pyxis/case-deforestation-monitoring">Deforestation by municipality</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-ml-scoring-api"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-ml-scoring-api/main/docs/img/hero.svg" width="100%" alt="Three identical letters fly into a glowing dial and a single seal comes out"></a><br><b><a href="https://github.com/sophie-pyxis/case-ml-scoring-api">Credit scoring API</a></b></td>
</tr></table>

[All projects](https://github.com/sophie-pyxis#featured-projects) · [Website](https://sophie-pyxis.github.io/) · [LinkedIn](https://www.linkedin.com/in/sophie-pyxis/) · [Articles](https://dev.to/sophie-pyxis)
<!-- /portfolio:bottom -->

## Licence and credits

[MIT](LICENSE). Written by Sophie Pyxis. Work goes straight to `main` in small commits, and CI checks each one.
