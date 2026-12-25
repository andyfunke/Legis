# Operators by Patron

Names and keys only. Read an entry with `book.py cut book.md KEY`.

## Chiron

Installs the constellation and checks every Patron is the pinned version before anything runs.

### chiron.install `book:10022004000000000000`

- in package `book:10022004200100000000` from owner
- out universe `book:10022004200200000000` to horus.dispatch.universe `book:1002200c200200000000`

## Supergit

Gives each piece a stable key and a content hash so it can be found, traced and checked.

### supergit.mint `book:1002201c000000000000`

- in tuple `book:1002201c200100000000` from host
- in payload `book:1002201c200200000000` from host
- out ref `book:1002201c200300000000` to host

### supergit.scan `book:1002201d000000000000`

- in inputs `book:1002201d200100000000` from owner, host
- out epoch `book:1002201d200200000000` to supergit.trace.epoch `book:1002201e200100000000`

### supergit.trace `book:1002201e000000000000`

- in epoch `book:1002201e200100000000` from supergit.scan.epoch `book:1002201d200200000000`
- out nodes `book:1002201e200200000000` to owner

### supergit.complete `book:1002201b000000000000`

- in contract `book:1002201b200100000000` from owner, host
- out commit `book:1002201b200200000000` to owner

## Legis

Splits the specification into slices and compiles the ordered steps. Shared scripts live here.

### legis.admit `book:10022012000000000000`

- in spec `book:10022012200100000000` from owner
- in cite `book:10022012200200000000` from owner
- out slice `book:10022012200300000000` to ariadne.audit.spec `book:10022002200400000000`, hecate.enumerate.slice `book:10022007200100000000`, horus.dispatch.packets `book:1002200c200300000000`, megistus.lower.slice `book:10022016200100000000`, megistus.testgen.slice `book:10022018200100000000`
- out gaps `book:10022012200400000000` to owner

### legis.compile `book:10022013000000000000`

- in manifest `book:10022013200100000000` from host
- in book `book:10022013200200000000` from owner
- out rail `book:10022013200300000000` to horus.dispatch.rail `book:1002200c200100000000`

## Horus

Sends each step to a worker with only its slice, takes the result back and routes repairs to the owner.

### horus.dispatch `book:1002200c000000000000`

- in rail `book:1002200c200100000000` from horus.heal.revision `book:1002200d200300000000`, legis.compile.rail `book:10022013200300000000`
- in universe `book:1002200c200200000000` from chiron.install.universe `book:10022004200200000000`
- in packets `book:1002200c200300000000` from legis.admit.slice `book:10022012200300000000`
- in decision `book:1002200c200400000000` from ada.checkpoint.decision `book:10022001200300000000`
- out frame `book:1002200c200500000000` to ada.checkpoint.instruction `book:10022001200100000000`, canary.observe.placement `book:10022003200100000000`
- out keys `book:1002200c200600000000` to host
- out note `book:1002200c200700000000` to owner

### horus.heal `book:1002200d000000000000`

- in finding `book:1002200d200100000000` from reaper.inquire.finding `book:1002201a200300000000`
- in ruling `book:1002200d200200000000` from horus.audit_ruling.allowed `book:1002200b200200000000`
- out revision `book:1002200d200300000000` to horus.dispatch.rail `book:1002200c200100000000`

### horus.audit_ruling `book:1002200b000000000000`

- in record `book:1002200b200100000000` from ariadne.audit.ruling `book:10022002200b00000000`
- out allowed `book:1002200b200200000000` to horus.heal.ruling `book:1002200d200200000000`
- out mail `book:1002200b200300000000` to owner, host

## Lovelace

Picks the one next move when a step settles or is held.

### ada.checkpoint `book:10022001000000000000`

- in instruction `book:10022001200100000000` from horus.dispatch.frame `book:1002200c200500000000`
- in evidence `book:10022001200200000000` from canary.observe.matrix `book:10022003200300000000`, jacquard.rubric.rows `book:10022010200200000000`, reaper.inquire.finding `book:1002201a200300000000`
- out decision `book:10022001200300000000` to horus.dispatch.decision `book:1002200c200400000000`

## Hecate

Enumerates: expands to what should be there and reduces what should not. In a build she only lists test cases.

### hecate.enumerate `book:10022007000000000000`

- in slice `book:10022007200100000000` from legis.admit.slice `book:10022012200300000000`
- out case_list `book:10022007200200000000` to megistus.testgen.case_list `book:10022018200200000000`

### hecate.expand `book:10022008000000000000`

- in charter `book:10022008200100000000` from owner
- in artifact `book:10022008200200000000` from owner
- out artifact `book:10022008200300000000` to owner
- out outcome `book:10022008200400000000` to owner
- out ledger `book:10022008200500000000` to owner

### hecate.reduce `book:10022009000000000000`

- in artifact `book:10022009200100000000` from owner
- in preservation `book:10022009200200000000` from owner
- in authorization `book:10022009200300000000` from owner
- out candidate `book:10022009200400000000` to owner

### hecate.up `book:1002200a000000000000`

- in artifact `book:1002200a200100000000` from owner
- out result `book:1002200a200200000000` to owner

### hecate.down `book:10022006000000000000`

- in artifact `book:10022006200100000000` from owner
- out result `book:10022006200200000000` to owner

Grammar that calls it:

- hecate-build `book:10012003000000000000`
- hecate-default `book:10012001000000000000`
- hecate-reduce `book:10012002000000000000`
- triple hecate ^ `book:10012008000000000000`
- triple hecate expand `book:1001200a000000000000`
- triple hecate reduce `book:1001200b000000000000`
- triple hecate v `book:10012009000000000000`

## Jacquard

States what would count as the promise being kept, before anyone builds it.

### jacquard.rubric `book:10022010000000000000`

- in commission `book:10022010200100000000` from owner
- out rows `book:10022010200200000000` to ada.checkpoint.evidence `book:10022001200200000000`, megistus.judge.claim `book:10022015200100000000`

## Megistus

Turns specification into tests and then code, and makes the six judgments, up and down.

### megistus.testgen `book:10022018000000000000`

- in slice `book:10022018200100000000` from legis.admit.slice `book:10022012200300000000`
- in case_list `book:10022018200200000000` from hecate.enumerate.case_list `book:10022007200200000000`
- out tests `book:10022018200300000000` to horus.run_suite.tests `book:1002200e200100000000`, megistus.lower.tests `book:10022016200200000000`

### megistus.lower `book:10022016000000000000`

- in slice `book:10022016200100000000` from legis.admit.slice `book:10022012200300000000`
- in tests `book:10022016200200000000` from megistus.testgen.tests `book:10022018200300000000`
- out code `book:10022016200300000000` to horus.run_suite.source `book:1002200e200200000000`, megistus.judge.claim `book:10022015200100000000`, megistus.up.claim `book:10022019200100000000`

### megistus.up `book:10022019000000000000`

- in claim `book:10022019200100000000` from megistus.down.correction `book:10022014200200000000`, megistus.lower.code `book:10022016200300000000`
- out counterexample `book:10022019200200000000` to megistus.down.counterexample `book:10022014200100000000`
- out support `book:10022019200300000000` to owner

### megistus.down `book:10022014000000000000`

- in counterexample `book:10022014200100000000` from megistus.up.counterexample `book:10022019200200000000`
- out correction `book:10022014200200000000` to megistus.up.claim `book:10022019200100000000`

### megistus.judge `book:10022015000000000000`

- in claim `book:10022015200100000000` from jacquard.rubric.rows `book:10022010200200000000`, megistus.lower.code `book:10022016200300000000`, megistus.repair.changed `book:10022017200200000000`, horus
- out G1-necessity `book:10022015200200000000` to horus
- out G2-sufficiency `book:10022015200300000000` to horus
- out G3-discrimination `book:10022015200400000000` to horus
- out G4-composition `book:10022015200500000000` to horus
- out G5-reconstruction `book:10022015200600000000` to horus
- out G6-closure `book:10022015200700000000` to horus
- out notes `book:10022015200800000000` to megistus.repair.failure `book:10022017200100000000`

### megistus.repair `book:10022017000000000000`

- in failure `book:10022017200100000000` from megistus.judge.notes `book:10022015200800000000`
- out changed `book:10022017200200000000` to megistus.judge.claim `book:10022015200100000000`

Grammar that calls it:

- loop-code `book:10012010000000000000`
- loop-join `book:10012015000000000000`
- loop-plan `book:1001200f000000000000`
- loop-reader `book:10012014000000000000`
- loop-repair `book:10012013000000000000`
- loop-root `book:10012012000000000000`
- loop-wire `book:10012011000000000000`
- megistus ^ `book:10012006000000000000`
- megistus ^v>< `book:1001200e000000000000`
- megistus v `book:10012007000000000000`

## Janus

Compares rival readings and finds the check that tells them apart.

### janus.compare `book:10022011000000000000`

- in frame `book:10022011200100000000` from owner, horus
- out ruling `book:10022011200200000000` to horus

## Canary

Compares what each step should have read with what it did read.

### canary.observe `book:10022003000000000000`

- in placement `book:10022003200100000000` from horus.dispatch.frame `book:1002200c200500000000`
- in read `book:10022003200200000000` from host
- out matrix `book:10022003200300000000` to ada.checkpoint.evidence `book:10022001200200000000`, reaper.inquire.matrix `book:1002201a200100000000`

## Reaper

Looks across the whole settled set for the earliest point it went wrong.

### reaper.inquire `book:1002201a000000000000`

- in matrix `book:1002201a200100000000` from canary.observe.matrix `book:10022003200300000000`
- in ruling `book:1002201a200200000000` from ariadne.audit.ruling `book:10022002200b00000000`
- out finding `book:1002201a200300000000` to ada.checkpoint.evidence `book:10022001200200000000`, horus.heal.finding `book:1002200d200100000000`

## Ariadne

Rules on a stopped run: its state, first break, cause and approval point. Never repairs.

### ariadne.audit `book:10022002000000000000`

- in session `book:10022002200100000000` from horus
- in report `book:10022002200200000000` from horus.run_suite.report `book:1002200e200400000000`, horus.spot_heal.status `book:1002200f200200000000`
- in canaries `book:10022002200300000000` from horus.run_suite.canaries `book:1002200e200600000000`
- in spec `book:10022002200400000000` from legis.admit.slice `book:10022012200300000000`
- in ast `book:10022002200500000000` from horus
- in asked `book:10022002200600000000` from owner
- out state `book:10022002200700000000` to owner
- out canary_status `book:10022002200800000000` to owner
- out class `book:10022002200900000000` to owner
- out next_action `book:10022002200a00000000` to owner, horus
- out ruling `book:10022002200b00000000` to horus.audit_ruling.record `book:1002200b200100000000`, reaper.inquire.ruling `book:1002201a200200000000`

## Not Patrons

horus.run_suite is a script: runs every test into one central report.

### horus.run_suite `book:1002200e000000000000`

- in tests `book:1002200e200100000000` from megistus.testgen.tests `book:10022018200300000000`
- in source `book:1002200e200200000000` from horus.spot_heal.patched `book:1002200f200300000000`, megistus.lower.code `book:10022016200300000000`
- in plan `book:1002200e200300000000` from host
- out report `book:1002200e200400000000` to ariadne.audit.report `book:10022002200200000000`, owner
- out red `book:1002200e200500000000` to horus.spot_heal.red `book:1002200f200100000000`
- out canaries `book:1002200e200600000000` to ariadne.audit.canaries `book:10022002200300000000`, owner

horus.spot_heal is a script: repairs only the node a red test points at.

### horus.spot_heal `book:1002200f000000000000`

- in red `book:1002200f200100000000` from horus.run_suite.red `book:1002200e200500000000`
- out status `book:1002200f200200000000` to ariadne.audit.report `book:10022002200200000000`
- out patched `book:1002200f200300000000` to horus.run_suite.source `book:1002200e200200000000`

examiner.independent is a role: a fresh examiner who built nothing.

### examiner.independent `book:10022005000000000000`

- in artifact `book:10022005200100000000` from horus
- out report `book:10022005200200000000` to horus
