![Bottles pass a checkpoint into a lake of three layers, while rejected ones go to a box of their own](docs/img/hero.svg)

# Beverage sales lakehouse

A small lakehouse that never loses a sale without saying so.

> **Mentoring case study.** Inspired by hiring challenges I have taken and by processes I have run, in the beverage sector. Rewritten from scratch with synthetic data and not affiliated with any company. I have 12+ years in data, including research, and have led and hired data teams.

## In one minute

Sales arrive with duplicates, impossible dates, unknown channels and returns. The easy pipeline drops what it does not understand, so the totals look clean and are wrong. This one keeps every row accounted for: **rows in = valid + quarantined + duplicates**. The run fails when amounts differ between layers.

### From file to answer

![Every row ends in the lake or in quarantine, never nowhere](docs/img/layers.svg)

## Decisions

| ADR | Decision | Why |
|---|---|---|
| [0001](docs/adr/0001-contract-as-data.md) | The contract is a file, not code | A rule can change without touching the pipeline |
| [0002](docs/adr/0002-keep-returns-and-unknowns.md) | Keep returns and unknown channels | Dropping them hides money |
| [0003](docs/adr/0003-rebuild-from-bronze.md) | Rebuild silver and gold from bronze | A repeated run changes nothing |
| [0004](docs/adr/0004-stop-the-release.md) | A failed check stops the release | A late report is better than a wrong one |

### Where 20,100 rows go

![All 20,100 rows are accounted for](docs/img/rows.svg)

## Results

| Check | Result |
|---|---|
| Rows accounted for | 20,100 = 19,900 valid + 100 quarantined + 100 duplicates |
| Net sales in silver, fact and summary | 1,225,728.66 in all three |
| Quarantine | 0.50%, limit 2% |
| Orphans in four dimensions | 0 |

## Run it

```sh
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"   # needs Java 17 or 21
beverage-lakehouse --root lake --generate
pytest
```

## Limits

- Runs on local Spark with Parquet. Delta Lake, Unity Catalog and orchestration are design choices for production and are not tested here.
- Products keep only their latest description. If history matters, make `dim_product` type 2.

## Study it

| Document | For |
|---|---|
| [Architecture](docs/architecture.md) | Views by reader, C4 levels and quality attributes |
| [Decisions](docs/adr) | Context, decision, options refused and consequences |
| [Mentoring guide](docs/mentoring.md) | Questions for engineers and architects |
| [Sources](docs/references.md) | Papers, theses, books and standards behind the choices |

## Licence and credits

[MIT](LICENSE). Written by Sophie Pyxis. Work goes straight to `main` in small commits, and CI checks each one.
