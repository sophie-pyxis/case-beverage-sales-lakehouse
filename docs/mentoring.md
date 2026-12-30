**English** | [Português](pt-BR/mentoring.md)

# Mentoring guide: beverage sales lakehouse

Read the README and play with the simulator first. Answer alone, in writing. Then compare with the list under each question and with the decision records.

## Senior engineer

**1. The source renames `amount` to `gross_amount`. Follow the file, step by step.**

- The header is compared with the contract before anything is written, so the load stops with `SourceError`.
- Readers keep the last release.
- The same name with another meaning would pass every check. No test finds that; only an agreement with the source does.

**2. The job dies after writing `fct_sales`. What does each reader see, and what do you repair?**

- A reader of the release sees the old release. A reader of the folder sees a new fact and an old summary.
- Nothing is repaired by hand. The load runs again.
- A strong answer asks how we know, and points to the test that fails at each of the 13 writes.

**3. Why is "rows in minus valid minus refused" a bad way to count duplicates?**

- The equation is true by construction, so it can never warn.
- A count is evidence only when it is made in another place, by other code.

**4. Two lines in one file have the same sale and different amounts. What now?**

- Neither may be chosen by luck. Both wait in quarantine with a reason.
- An exact copy is a different case: one stays, and the other names the line that stayed.

## Principal engineer

**5. When does the full rebuild stop being right? Give a number and say how you measure it.**

- A share of the time window, not a number of rows. The measurement is `make measure`.
- What comes next: merge only changed batches. What it costs: separate paths for late rows, corrections and refused batches.
- Why Spark is not the next step.

**6. Somebody runs VACUUM on Friday, after a refused load. What happens on Monday?**

- VACUUM protects the newest version. After a refused load, that is not the version that readers use.
- Once its waiting time has passed, the files of the release are gone, and the report fails.
- `clean()` protects the versions that releases point to. A better answer also asks who has the right to run VACUUM.

**7. Two schedulers start the same load. Which guarantee do you have, and who gives it?**

- Both may write. Only one may publish, because both replace the same pointer and Delta refuses the second.
- The guarantee comes from the storage and not from a check in Python, which would leave a gap.
- On real Amazon S3 it depends on the configuration, and the emulator does not prove it.

**8. The limit of 2% was never crossed, and the north has been wrong for a month. How did that happen?**

- The share was measured over too many rows: the whole batch, or worse, the whole history.
- A second limit for each group, with a minimum size, so that small groups do not raise false alarms.
- What still gets through: a region that sends nothing at all. That needs a list of what should arrive.

## Principal architect

**9. A sales director asks why the number for April changed. What must the architecture be able to say?**

- Which release said what, which batch changed it, and by how much. The releases can be compared.
- Who tells the readers, and before which meeting. This is a duty of a person, not of a table.

**10. Another team wants to read `gold/fct_sales` directly with its own tool. Do you allow it?**

- Reading the folder skips the audit, and permissions cannot tell a released version from another one.
- The options: a view or copy that is published for them, a shared catalogue, or a written acceptance of the risk.
- The cost of each option for that team, and the sign that a catalogue pays off.

**11. Who owns the quarantine?**

- The team that can repair the source, with a time limit and a number that somebody looks at.
- A quarantine without an owner is a slow way to lose data.

**12. You have to defend DuckDB in front of a team that knows only Spark. What do you say, and what do you admit?**

- One process, three packages, the same total to the cent, and seconds in place of a cluster.
- Memory of one computer is a hard limit. The format of the tables is open, so the engine can change later.
- The skills of the team are part of the cost. Refusing the change can be the right decision.

## How to read an answer

| Level | Look for |
|---|---|
| Senior engineer | A correct solution, its tests, and how it fails |
| Principal engineer | The refused option, what breaks at ten times the volume, and the cost |
| Principal architect | Who owns the decision, when to revisit it, and what it forces on other teams |

## The same idea in other repositories

Read the two decisions side by side. The idea is the same, and the reasons are not.

| Idea | Here | There |
|---|---|---|
| Readers move with one write | [0005](adr/0005-write-audit-publish.md) | [Azure references: a table log with a conditional write](https://github.com/sophie-pyxis/azure-architecture-reference/blob/main/docs/adr/0003-table-log-with-conditional-write.md) |
| Every row has one counted destination | [0007](adr/0007-three-destinations.md) | [LoL line-ups: typed keys and counted refusals](https://github.com/sophie-pyxis/lol-win-prediction/blob/main/docs/adr/0004-typed-keys-and-counted-refusals.md) |
| Stop, or continue with a mark | [0008](adr/0008-judge-batch-and-group.md) | [GRARED: refuse the impossible, warn about the unlikely](https://github.com/sophie-pyxis/IAG_USP-GRARED-v2/blob/main/docs/adr/0004-refuse-or-warn.md) |
| What an emulator does not prove | [0009](adr/0009-emulators-only.md) | [Credit score: the laptop and the cloud run the same rules](https://github.com/sophie-pyxis/case-ml-scoring-api/blob/main/docs/adr/0005-rules-apart-from-adapters.md) |

**Compare.** This case stops a release for one bad group, and GRARED warns about an unlikely value and goes on. What is different about the reader of each result?

Which level would each decision have in your company, and who would approve it? The [decision guide](https://github.com/sophie-pyxis/adr_hub/blob/main/docs/decision-guide.md) of ADR Hub helps you to answer.

The free course [Sopa Architecture Formation](https://sophie-pyxis.github.io/sopa-architecture-formation/#casos) lists the lessons that use this repository.
