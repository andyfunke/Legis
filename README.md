# Legis

Legis is the Patron responsible for instruction order. Given an authorized commission, it expands the Execution and Healing programs into individually addressed operations and identifies the next permitted handoffs.

[Patron operator](skills/legis/SKILL.md) · [Instruction book](skills/legis/references/Legis.json) · [Component responsibilities](skills/legis/references/components.md) · [Reply contracts](skills/legis/references/contracts.json) · [Calling convention](skills/legis/references/PROCEDURE.md)

Horus owns dispatch and the execution cursor. Ada Lovelace selects among eligible operations and consumes returns. Legis supplies the ordering rules they share.

## Try the compiler

Run these commands with Python 3.10 or later from the repository root.

```sh
python3 skills/legis/scripts/legis.py tests/commission.json
python3 -m unittest discover -s tests
```

The example builds an instruction schedule for a producer and a reader. The compiler emits a subordinate artifact called a **rail**. Each entry names a recipient, prerequisites, expected output and return address. The host supplies the actual operators and verifies their effects. Compilation gives no execution credit.
