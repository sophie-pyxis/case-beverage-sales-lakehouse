**English** | [Português](pt-BR/architecture.md)

# Architecture: beverage sales lakehouse

## Who reads what

ISO/IEC/IEEE 42010 describes an architecture through its readers and their concerns. Each view below answers one of them.

| Reader | Question | View |
|---|---|---|
| Sales director | Can I trust this total? | [After the alarm](#after-the-alarm) |
| Analyst | What can I join? | [The star](#the-star) |
| Data engineer | What runs, and in which order? | [Containers](#containers), [One load](#one-load) |
| Operator | It failed at night. What now? | [Failure and recovery](#failure-and-recovery) |
| Principal architect | When does this design stop being right? | [When to change the engine](#when-to-change-the-engine) |

### Context

![People send files or read releases; nobody reads a table while it is written](img/context.svg)

### Containers

![Twelve tables get a new version, and one more commit moves readers](img/parts.svg)

### One load

![The refused load wrote all its files, and the report did not notice](img/publish.svg)

### After the alarm

![The same alarm has two consequences](img/alarm.svg)

### The star

![One fact and four dimensions](img/model.svg)

### Failure and recovery

![Four failures have one repair: run the load again](img/failures.svg)

![Only one state of a batch is visible to readers](img/life.svg)

### When to change the engine

![Load time at three sizes](img/volume.svg)

![Three engines, chosen by the time window](img/choose.svg)

## The parts of the code

| Module | Knows | Does not know |
|---|---|---|
| `contract.py`, `rules.py` | Rules and limits | Files, tables, storage |
| `sql/*.sql` | Rows and sums | Where the rows are stored |
| `store.py` | Delta Lake and addresses | What a sale is |
| `release.py` | Which versions belong together | What the tables mean |
| `pipeline.py` | The order of the steps | The details of any step |
| `reader.py` | How a report opens data | How the data was made |

The rules are apart from the storage, because the same rules run on a folder, on S3 and on Azure Blob. There is no layer of interfaces between them: one class, `Lake`, is enough, and a second one would only add names.

## Quality attributes and their evidence

The names come from ISO/IEC 25010:2023. An attribute without evidence is a wish.

| Attribute | How the design gives it | Evidence |
|---|---|---|
| Reliability: fault tolerance | Readers follow a pointer that moves last | `test_a_crash_at_any_write_leaves_the_old_release_whole`, at each of 13 writes |
| Reliability: recoverability | The repair is always "run it again" | The same test loads again after each crash |
| Functional correctness | Two independent counts and three equal sums | `audit.sql`, checks 1, 2 and 5 |
| Consistency for readers | One snapshot of the pointer fixes all versions | `test_a_reader_during_five_loads_never_sees_a_mix`; 0 mixed reads of 244 in `timings.json` |
| Safe concurrency | The storage refuses the second publication | `test_exactly_one_of_four_simultaneous_publications_wins`, and the same on both emulators |
| Performance efficiency | Everything runs in one process | 2,010,000 rows in 6.67 s on one laptop |
| Security: confidentiality | A remote address without a local endpoint is refused | `test_isolation.py` |
| Maintainability | A business rule is one word in a file | `test_each_rule_of_the_contract_changes_the_result` |
| Flexibility: installability | A normal install contains contract and SQL | `test_a_normal_install_contains_the_contract_and_the_sql` |

## What the emulators do not show

| Subject | On this computer | In a real cloud |
|---|---|---|
| Permissions | Every key opens everything | Loader and reader need separate roles |
| Latency | Under a tenth of a second per table | Network, distance and throttling |
| Limits | None | Requests per second and per prefix |
| Cost | None | Storage of old versions, requests, traffic |
| Rival writers on Amazon S3 | The emulator refused the second writer | The documentation of delta-rs asks for a locking provider on Amazon S3; follow it |
| Azure Data Lake Storage Gen2 | Not supported by Azurite | Folders and access lists behave differently |

## The optional way to a real cloud

[`infra/aws/main.tf`](../infra/aws/main.tf) describes one private bucket and two policies. The reader policy opens only `gold/` and `release/`, so quarantine stays private. The files pass `tofu validate`. They were never applied, and nobody should assume that they work without a trial in a test account.

Four things must change in the code first, on purpose and in review:

1. `Lake` refuses every address that is not local. That wall must be replaced by an allowlist of buckets.
2. The locking provider for Amazon S3 must be set up.
3. Keys must come from the role of the machine, never from settings.
4. `clean()` must run on a schedule. A rule of the bucket that deletes by age would destroy the current release.

## Relation to TOGAF

The case is one small project, so it touches only some phases of the Architecture Development Method.

| Phase | Where |
|---|---|
| A. Architecture Vision | README, *The problem in one minute* |
| B, C and D. Business, Information Systems and Technology | The views above |
| E. Opportunities and Solutions | Decision records, with the refused options |
| G. Implementation Governance | The audit, the tests and the CI |
| H. Architecture Change Management | *The sign that it is time to change* in each record |

BIAN is a model for banks, so it is not used here.
