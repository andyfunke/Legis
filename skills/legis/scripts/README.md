# Legis scripts

Use these; write a new script only when none fits, then add it here and run `keys.py index`.
Run any of them by name with `keys.py run NAME ...`, which refuses a script that changed
without a new key. A step carries the script's key; a worker gets the command and its
result, never the source. `SUPERGIT` names Supergit's `hashing.py` outside a materialized
package; TypeScript work needs `TYPESCRIPT`, the installed `typescript` package.

| Script | Does | Command | In | Out | Called by |
|---|---|---|---|---|---|
| `fetch.py` | Fetch and verify every locked Patron | `fetch.py LOCK PACKAGE` | lock | package | install |
| `slices.py` | Keyed spec and doctrine pieces, manifest | `slices.py admit SPEC STORE NS [--cite OTHER]`, `manifest SPEC NAME`, `changed A B` | spec | store, manifest | admission, every dispatch |
| `keys.py` | The one resolver for pieces, doctrine, scripts | `keys.py resolve STORE REF`, `run`, `index` | key@revision | exact bytes | all |
| `run_suite.py` | Suite run and blank run, Python and TypeScript | `run_suite.py SUITE SOURCE MODULE...` | suite, source | cases, verdict | `horus.run_suite` |
| `spot_heal.py` | One-function repair loop | `spot_heal.py ROOT --failing CMD ...` | source, tests | patched file, record | `horus.flash` |
| `born.py` | Runs each test on a stand-in, a right answer and a wrong answer; accepts it only if it can fail and can pass; hashes the marks | `born.py FEATURE.json --out DIR`, `born.py screen PLAN.json --out DIR`, `born.py verify FEATURE.json REPORT` | tests, witness files, source | `born-NAME.json` (one mark per test) | `horus.born`, after each test writer |
| `report.py` | Runs every feature's tests, the wiring checks and the root suite; one report; heals only reds | `report.py PLAN.json --out DIR [--freeze] [--propose CMD] [--correct CMD]` | plan, tests, source | `report.json`, `report.md`, healed source | after the last code write, and any time |
| `tombstone.py` | Canary's sentinels for fixed defects: open, challenge, rebind, retire | `tombstone.py born\|check\|list\|rebind\|retire ... --home DIR` | plan, failing test | `DIR/log.jsonl`, `DIR/ast`, `DIR/trees` | `report.py` on every run; a repair run by hand |
| `relock.py` | Rewrite the version locks after Legis or Horus changed | `relock.py horus\|chiron CLONE --legis L [--horus H --package P]` | committed clones | lock files | a change to Legis or Horus |
| `contracts_gen.py` | Writes the Shared types and Typed ports tables as Python and TypeScript contracts | `contracts_gen.py SPEC.md OUTDIR` | spec | `OUTDIR/contracts/` | before the first code dispatch |
| `audit.py` | Ariadne's audit: witnesses, settled fields, at most one read-only worker, one ruling | `audit.py --out DIR --session DIR [--report report.json] [--ask CMD]` | stopped session, report | `audits/*.json`, a block in `report.md` | a stall, a red left after spot heal, an edited gate, or the owner asking |
| `ts_nodes.mjs` | TypeScript parser half | used by the two above | `.ts` | outline, blank | |
| `work_queue.py` | Queue between a run and its workers | `work_queue.py Q list`, `finish ID:TOKENS` | requests | replies | the host |
| `export.py` | Ledger and Canary matrix | `export.py PACKAGE SESSION OUT` | session folder | JSON | after a run |
| `book.py` | Keyed book of operators, ports and edges; checks it; walks an output back to its pieces | `book.py build NODES STORE NS`, `mark STORE FILE`, `views BOOK VIEWS DIR`, `check-views BOOK VIEWS DIR`, `cut FILE KEY`, `check STORE`, `entry STORE NAME`, `parse STORE TEXT`, `walk STORE REF` | nodes | book, faults, gaps | when the book changes, and to trace a value |
| `knot.py` | The Knot of a patch: a table of seams kept as revisions of one record; stop causes for ring and open seams | library: `open`, `extend`, `tie`, `tombstone`, `reopen`, `refute`, `close` | pin, seams | Knot revision | the patch runner |
| `order.py` | Orders a patch's moves and groups them into stations by a static rule; checks the plan | library: `order_moves`, `stations`, `attach_tests`, `check` | moves, Knot | stations | the patch runner |
| `isis_find.py` | Finds every place a patch touches by code: symbols, uses, imports, tests, docs, string and config hits | library: `index`, `expand`, `widen` | tree root, picked symbols | seams | the patch runner |
| `tie.py` | Ties a station's seams by code: parse, readers of removed names, readers of added names, tests for made parts | library: `tie` | scratch tree, Knot | Knot, failed groups | the patch runner |
| `tombtests.py` | Writes four tombstone tests per forbidden name | library: `write` | rubric | test files | the patch runner |
| `isis_canary.py` | Placements of a patch: what must be read after it and what must be gone, observed by code | library: `roster`, `observe` | Knot, tree | matrix | the patch runner |
| `isis.py` | The patch rail: pin, find, claims, rubric, tests, plan, cut, tie, observe, run, heal, judge, close; holds with a mailed record | library: `run`, `heal`, `hold`, `retry`, `tick` | repo, base, request, host, workers | branch and draft, or Held | Horus |
| `legis.py` | Compile the instruction order | `legis.py MANIFEST` | manifest | positions | Horus |

Kept in Horus because it is the dispatcher itself: `legis_host.py`. Kept in Chiron:
`dispatch.py` (package check and line transport). Not generalized: a driver's task wording
for each operator and its mechanical positions; those remain host work.

`walk.py SESSION HASH` walks a run's recorded nodes (`SESSION/ast`) from an output hash back to the specification. It exits 1 and names the step when a node is missing or changed.

## Why `isis.py` writes its own removal records and does not call `tombstone.py`

`tombstone.py` keeps a book of defects that were fixed: it asks across runs whether a fixed defect has come back. The patch rail has a different job. When it removes a name, it needs one record per removed seam that says the old line is gone and which frozen test proves the name is absent. That record is made from the Canary matrix and the FORBID row's tests in `isis.py` (`tombstone_stub`), and `tombtests.py` writes the four tests. The two do not share state, so neither one can hide the other.

