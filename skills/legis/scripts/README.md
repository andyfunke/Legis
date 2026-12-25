# Legis scripts

Use these; write a new script only when none fits, then add it here and run `keys.py index`.
Run any of them by name with `keys.py run NAME ...`, which refuses a script that changed
without a new key. A step carries the script's key; a worker gets the command and its
result, never the source. `SUPERGIT` names Supergit's `hashing.py` outside a materialized
package; TypeScript work needs `TYPESCRIPT`, the installed `typescript` package.

| Script | Does | Command | In | Out | Called by |
|---|---|---|---|---|---|
| `fetch.py` | Fetch and verify every locked Patron | `fetch.py LOCK PACKAGE` | lock | package | install |
| `slices.py` | Genesis: fill the run's AST from the spec, one node for each piece, epoch and handoff; manifest | `slices.py admit SPEC SESSION/ast NS [--cite OTHER]`, `packet AST NAME`, `manifest SPEC NAME` | spec | AST nodes, manifest | before the run, every dispatch |
| `keys.py` | The one resolver for pieces, doctrine, scripts | `keys.py resolve STORE REF`, `run`, `index` | key@revision | exact bytes | all |
| `run_suite.py` | Suite run and blank run, Python and TypeScript | `run_suite.py SUITE SOURCE MODULE...` | suite, source | cases, verdict | `horus.run_suite` |
| `flow.py` | Canaries: lay markers in product code, remove them exactly, the canary box and its two graphs | `flow.py lay\|strip\|scan PATH`, `flow.py counts BOX`, `flow.py near BOX FEATURE` | product files | marked or restored files, counts | Horus at every code return, `report.py` |
| `flow_py.py`, `flow_ts.mjs` | Record each canary that fires during a test run | loaded by `run_suite.py` | `RHA_FLOW_FILE` | one line per firing | `report.py` |
| `spot_heal.py` | One-function repair loop | `spot_heal.py ROOT --failing CMD ...` | source, tests | patched file, record | `horus.flash` |
| `testgen.py` | Testgen: numbers the English suite and reads two booleans, born red and born green, off each sentence and each lowered test. Runs nothing and makes nothing up | `testgen.py words TREE.json`, `testgen.py code TREE.json TEST_FILE ...` | case tree, test files | one mark per sentence or test | Horus at `horus.born`, and again before every suite run, the central report and a release |
| `report.py` | Runs every feature's tests, the wiring checks and the root suite; one report; heals only reds | `report.py PLAN.json --out DIR [--freeze] [--propose CMD] [--correct CMD]` | plan, tests, source | `report.json`, `report.md`, healed source | after the last code write, and any time |
| `tombstone.py` | Canary's sentinels for fixed defects: open, challenge, rebind, retire | `tombstone.py born\|check\|list\|rebind\|retire ... --home DIR` | plan, failing test | `DIR/log.jsonl`, `DIR/ast`, `DIR/trees` | `report.py` on every run; a repair run by hand |
| `relock.py` | Rewrite the version locks after Legis, Horus or another Patron changed | `relock.py horus\|chiron CLONE --legis L [--horus H --package P] [--also NAME=CLONE]` | committed clones | lock files | a change to a pinned Patron |
| `contracts_gen.py` | Writes the Shared types and Typed ports tables as Python and TypeScript contracts | `contracts_gen.py SPEC.md OUTDIR` | spec | `OUTDIR/contracts/` | before the first code dispatch |
| `audit.py` | Ariadne's audit: witnesses, settled fields, at most one read-only worker, one ruling | `audit.py --out DIR --session DIR [--report report.json] [--ask CMD]` | stopped session, report | `audits/*.json`, a block in `report.md` | a stall, a red left after spot heal, an edited gate, or the owner asking |
| `ts_nodes.mjs` | TypeScript parser half | used by the two above and `flow.py` | `.ts` | outline, blank, canary sites | |
| `export.py` | Ledger and Canary matrix | `export.py PACKAGE SESSION OUT` | session folder | JSON | after a run |
| `book.py` | Keyed book of operators, ports and edges; checks it; walks an output back to its pieces | `book.py build NODES STORE NS`, `mark STORE FILE`, `views BOOK VIEWS DIR`, `check-views BOOK VIEWS DIR`, `cut FILE KEY`, `check STORE`, `entry STORE NAME`, `parse STORE TEXT`, `walk STORE REF` | nodes | book, faults, gaps | when the book changes, and to trace a value |
| `legis.py` | Compile the instruction order | `legis.py MANIFEST` | manifest | positions | Horus |

Kept in Horus because it is the dispatcher itself: `legis_host.py`. Kept in Chiron:
`dispatch.py` (package check and line transport). Not generalized: a driver's task wording
for each operator and its mechanical positions; those remain host work.

`walk.py SESSION HASH` walks a run's recorded nodes (`SESSION/ast`) from an output hash back to the specification. It exits 1 and names the step when a node is missing or changed.
