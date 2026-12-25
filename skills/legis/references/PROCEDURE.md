# Calling convention

## Admission and compilation

The input manifest names the commission, authority revision, execution run, Jacquard card occurrences and crossing occurrences. Each crossing has its own ID even when endpoints repeat. IDs are stable source addresses supplied by the host. Use [the example](../../../tests/commission.json) for the JSON shape.

An Execution job waits for all predecessor jobs to be admitted. Independent lanes may overlap. Each instruction names its immediate prerequisites. The graph join includes collection even for a commission without crossings. Root Testgen and integration tests remain distinct. Bind every generated case to its frozen source, oracle and actual observation before declaring test coverage.

## Ouroboros

Horus issues a job immediately to Ada. Before dispatch Ada selects an enabled instruction and binds the local prediction, the job-level prediction, recipient, remaining allowance and conditional returns. Horus arms the return before granting the effect. Each recipient returns to Ada. Ada compares imminent progress and epochal progress, preserves healthy ownership, reconciles uncertain effects and chooses the next lawful move. Admission of the whole job returns control through Nexus. A worker stopping cannot close an unresolved job.

The host records Supergit identity before operations and a receipt for what each reader actually read, and settles them at each cut. Hooks do not recursively invoke themselves. Treat absent evidence as a verification duty. Preserve one compact session export. If volatile state disappears, reconcile surviving effects before redispatch.

## Healing

Healing is a tier of the same queue, not a second program. Its one instruction is `horus.flash`.

1. Offenders come from the central report, open findings, the examiner and the final judgment. Code names for each the function, the epoch or handoff that owns it and its key.
2. The swarm: one fresh healer for each owner, all at once, with the original slice, the frozen tests, what was built and the offenders. Horus lays a repair in, runs what it can reach, and keeps it only if something red turned green and nothing green turned red.
3. Flash healing for what survives: Ariadne names the cause and the owner, and one fresh agent gets her ruling and what every earlier attempt did. A test that contradicts the slice is written again by a new author. A gap in the specification is held by name for the owner.
4. After a repair the product is examined again. Healing calls no Hecate or Jacquard and expands nothing.

## Engines

Three engines write from rows without a model: `testgen` the tests, `codegen` the code, `oraclecompiler` the repair of what a compiler refuses. Horus is the rail: it hands out the job and runs the checks. Archimedes is the calculus: it says whether one answer fits, several or none. The specification is taken as it stands and is never judged here.

1. After Admission `legis.holes` lists for each feature what its rows and types settle and which spots they leave open. A feature whose rows can't be read or clash is held by name.
2. Before Testgen of a feature with a spot that needs a rule: Hecate writes its sentences (`hecate.sentences`). Two agents who never see each other's work lower them, one to rules, one to cases (`megistus.rules`, `megistus.cases`). For an operation that draws, a third agent writes the rows of its screen at the same time (`megistus.screens`); they are laid and compiled at once, refused once with every reason, and frozen behind the rules. A screen refused twice stays open and is built as before; the rules stay. `legis.ask` finds the inputs on which a wrong rule would show, `megistus.answers` answers them from the sentences, `legis.rows` freezes what agrees. A sentence that is no row goes to the English Testgen.
3. In Build, after the suite is frozen, `codegen.emit` writes the feature's files. If no spot is open, no builder is started. Otherwise the builder writes only the open spots and names its picks, and the engine runs once more with them. The engine's files belong to the engine: no agent changes them.
4. `oracle.check` runs when a feature is built, and again after Wiring and after a repair for each feature whose files changed. One repair that fits is laid in. When several fit, a fresh agent picks (`oracle.choose`); when none fits, a fresh agent repairs the feature (`oracle.node`), never the agent that wrote it. It ends when the compiler is satisfied or when an answer comes back on the same files; the rest goes to Healing.

A step that fails, or an engine that is switched off, leaves its part of the rail exactly as it was. `Run(settings={'mechanical': False})` switches all of it off.

## Convergence and exceptional routes

**Standard Build order: code first.** Tests are written once. Code is written for every ready feature. Plan, code and wire gates and their upward and downward passes are advisory and are not dispatched; notes already recorded go into the report. `scripts/report.py` runs every feature's tests, the wiring checks and the root suite with no model and writes one report; a test that is missing, skipped, not loaded or passes with its module blanked is never green. Only reds are healed, as said above, and the report shows every test that a new author wrote again. Megistus judges once at the end from the report and the hash keys, then a fresh examiner checks the product. Where a gate does run, a failed one is never accepted: its judgments become offenders and go to Healing, then a fresh judge looks. A specification gap is recorded for the owner. A gate that edits what it judges is void. Testgen: from its own specification slice Triple Hecate writes the feature's suite in plain English, one sentence for each test, with what is given, what happens and what is seen; the root suite is written the same way. Megistus lowers each sentence into one test that carries the sentence's number. Born red, born green: Horus reads two booleans with `scripts/testgen.py`, off each sentence and then off each test. Born red says it should fail while nothing is built; born green says it would pass while nothing is built, a corpse. Only born red and not born green is admitted. They are coarse filters against what is obviously wrong and claim nothing more: nothing is run and no stand-in feature is made up. What is turned back goes to its writer once, with the reason; there is no third pass. A sentence that still has no admitted test is open: it is listed by name, its feature goes on, and the release is held. Horus freezes the suite and reads the booleans again from the files before every suite run, the central report and a release. The suite has no limit and is never reduced or judged. Megistus checks necessity, sufficiency, discrimination, composition, reconstruction and closure on one current claim. All six must pass. No job has a limit of its own: an agent that writes more without a finished piece than any other of its tier needed is told to put down the next piece, and cut off if it overflows again. Its finished pieces stay and a fresh agent gets the rest.

For material rivals call Janus. For a stalled crossing invoke Horus intervention under Ada's decision. Preserve blocks through deferral and resume only on a changed prerequisite. A terminal hold produces a partial result with the debt intact. Reproduction requires a separate commission condition. Each branch returns to its saved caller. Keep unaffected siblings eligible.
