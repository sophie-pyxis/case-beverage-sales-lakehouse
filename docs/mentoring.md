# Mentoring guide: Beverage sales lakehouse

Read the README first, answer alone, then compare with the decision records.

1. A new channel appears on Friday night. What happens to the Monday report, and who is told?
2. Net sales went up 3% after a refactor. Which check would you look at first?
3. When does a full rebuild stop being the right choice? Give a number and how you would measure it.
4. The source renames `amount`. Trace what happens, layer by layer.
5. Who should own the quarantine table?

## What a good answer has

| Level | Expect |
|---|---|
| Senior engineer | A correct solution, its tests and its failure modes |
| Principal engineer | The option refused, what breaks at ten times the volume, and the cost |
| Principal architect | Who owns the decision, when to revisit it, and what it forces on other teams |
