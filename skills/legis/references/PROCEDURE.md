# Calling convention

## Admission and compilation

The input manifest names the commission, authority revision, execution run, Jacquard card occurrences and crossing occurrences. Each crossing has its own ID even when endpoints repeat. IDs are stable source addresses supplied by the host. Use [the example](../../../tests/commission.json) for the JSON shape. A manifest without a healing call selects Execution.

An Execution job waits for all predecessor jobs to be admitted. Independent lanes may overlap. Each instruction names its immediate prerequisites. The graph join includes collection even for a commission without crossings. Root Testgen and integration tests remain distinct. Bind every generated case to its frozen source, oracle and actual observation before declaring test coverage.

## Ouroboros

Horus issues a job immediately to Ada. Before dispatch Ada selects an enabled instruction and binds the local prediction, the job-level prediction, recipient, remaining allowance and conditional returns. Horus arms the return before granting the effect. Each recipient returns to Ada. Ada compares imminent progress and epochal progress, preserves healthy ownership, reconciles uncertain effects and chooses the next lawful move. Admission of the whole job returns control through Nexus. A worker stopping cannot close an unresolved job.

The host records Supergit identity and expected Canary placements before operations, actual reads at consumption and a settlement matrix at each cut. Hooks do not recursively invoke themselves. Treat absent evidence as a verification duty. Preserve one compact session export. If volatile state disappears, reconcile surviving effects before redispatch.

## Healing and re-entry

Add a healing object containing a fresh run ID, a caller copied from the suspended Execution instruction, an owner card, original revision and an ordered list of affected reader occurrences. The caller adds its attempt and ticket to the execution address. The compiler checks the address against a fresh expansion. Horus checks ticket ownership against the live suspended slot. The owner may differ from the caller.

1. Settle the reached population including contrary successes, missing observations and blocked readers. Canary compares expected and actual. Reaper identifies the supported cause.
2. Take Reaper's located fault to the one owning node. Run Megistus in both directions on that repair premise. Release Flash Healing only with a current finding, owner, original revision and repair grant. Healing calls no Hecate or Jacquard and expands nothing beyond the failing node. Flash Healing runs `scripts/spot_heal.py`: code locates the failing function, one worker call per round offers several small patches, repeats are dropped by parsed structure, and each is tried on the failing test, the node's suite and its readers. At the cap the node is set aside.
3. Reopen the affected readers, watched absences and joins. For each reader, place the expected observation, execute the actual reader, observe the read and judge the crossing. Recompose the parent and settle again.
4. Ada checks the child identity, exact caller ticket, corrected revision and consumption. Atomically consume that return once. Dispatch a fresh attempt at the saved Execution position with the original operand and updated revision. Only a successful recheck advances it. Quarantine stale, conflicting or swapped returns. Reconcile duplicate delivery without repeating effects.

## Convergence and exceptional routes

**Standard Build order: code first.** Tests are written once. Code is written for every ready feature. Testgen, plan, code and wire gates and their upward and downward passes are advisory and are not dispatched; notes already recorded go into the report. `scripts/report.py` runs every feature's tests, the wiring checks and the root suite with no model and writes one report; a test that is missing, skipped, not loaded or passes with its module blanked is never green. Only reds are healed. A test that contradicts the specification may be corrected by a worker other than the code author, citing the specification key, and the report shows the change. Megistus judges once at the end from the report and the hash keys, then a fresh examiner checks the product. Where a gate does run (the final one, Healing, or the judged order), a failed gate is never accepted. It gets a spot repair limited to the named judgments, by a worker other than the judge, then a fresh report-only gate; repeats are dropped, and after three repairs the feature is set aside with its open notes while the others continue. A specification gap is recorded for the owner. A gate that edits what it judges is void. Triple Hecate is called only in Testgen, to enumerate once the cases a feature's tests must cover (and once for the root tests). The list is capped, an overrun is recorded as truncated, and it is never repeated, reduced or judged. Megistus checks necessity, sufficiency, discrimination, composition, reconstruction and closure on one current claim. All six must pass. A failed correction returns to settlement with the failed revision and requires a fresh diagnosis and grant.

For material rivals call Janus. For a stalled crossing invoke Horus intervention under Ada's decision. Preserve blocks through deferral and resume only on a changed prerequisite. A terminal hold produces a partial result with the debt intact. Reproduction requires a separate commission condition. Each branch returns to its saved caller. Keep unaffected siblings eligible.
