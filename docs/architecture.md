# Architecture: Beverage sales lakehouse

## Who reads what

Organised as ISO/IEC/IEEE 42010 suggests: a reader, their concern and the view that answers it.

| Reader | Concern | View |
|---|---|---|
| Sales director | Can I trust this total? | Where the rows go |
| Data engineer | What runs, in which order? | From file to answer |
| Analyst | What can I join? | Data model |
| Principal architect | How does it fail? | Why totals go wrong |

### Data model

![One fact and four dimensions answer the three questions](img/model.svg)

### Why totals go wrong

![Four quiet causes make a sales total wrong](img/causes.svg)

## Quality attributes

Names from ISO/IEC 25010. An attribute without evidence is a wish.

| Attribute | How the design gives it | Evidence |
|---|---|---|
| Reliability | Rerunning a batch replaces only that batch | `test_running_a_batch_twice_changes_nothing` |
| Functional correctness | Amounts reconcile between layers | `amounts reconcile` check |
| Maintainability | Rules live in one contract file | `contracts/sales.yml` |
| Performance efficiency | Full rebuild, enough for this volume | Not measured at scale |

## Where it sits in an enterprise method

| Document | TOGAF ADM phase |
|---|---|
| README, *In one minute* | A, Architecture Vision |
| Views above | B, C and D, Business, Information Systems and Technology |
| Decision records | E, Opportunities and Solutions |
| CI and tests | G, Implementation Governance |

