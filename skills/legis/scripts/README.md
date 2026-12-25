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
| `locate.py` | Names the function a failing test points at, and lists a file's functions | imported | source, error | node, outline | `report.py`, the host |
| `enclosure.py` | The live enclosure: every wrong version of a feature's rows in one sieve, blind and aimed runs on idle processors until none is open. No limits, no model | `enclosure.enclose(rows, wrong, cases)`, `prove` | rows as code | runs, an ending for each wrong version | `mechanical.py`, `built.py` |
| `built.py` | Check of a built feature: open pieces, surface, and the feature beside its rows. Changes nothing | `built.py rows STORE SCOPE MODULE TESTDIR --out FILE [--beside]`, `built.py MODULE TESTDIR PATH[:PATH]`; `surface`, `beside` | feature, suite, rows | open pieces, additions, a failing run | Horus, after Featuregen |
| `mechanical.py` | The mechanical Testgen on the live enclosure, for a scope with rows as code: cases, open rows with their survivors, the test files, and which survivors English's tests strike off. No model | `mechanical.perform(frame, tests, paths, active, stop)`; `mechanical.py cases\|write STORE SCOPE --out DIR`, `closes OPEN.json TESTS` | rows as code | `suite.json`, `cases.json`, `open.json`, `enclosure.json`, tests | the bound runner, in Horus's Testgen lanes |
| `testgen.py` | Testgen: numbers the English suite and reads two booleans, born red and born green, off each sentence and each lowered test. Runs nothing and makes nothing up | `testgen.py words TREE.json`, `testgen.py code TREE.json TEST_FILE ...` | case tree, test files | one mark per sentence or test | Horus at `horus.born`, and again before every suite run, the central report and a release |
| `report.py` | Runs every feature's tests, the wiring checks and the root suite; one report, with the offender of every red | `report.py PLAN.json --out DIR [--freeze] [--only a,b]` | plan, tests, source | `report.json`, `report.md`, or `part.json` with `--only` | after the last code write, and any time |
| `tombstone.py` | Sentinels for fixed defects: open, challenge, rebind, retire | `tombstone.py born\|check\|list\|rebind\|retire ... --home DIR` | plan, failing test | `DIR/log.jsonl`, `DIR/ast`, `DIR/trees` | `report.py` on every run; a repair run by hand |
| `relock.py` | Rewrite the version locks after Legis, Horus or another Patron changed | `relock.py horus\|chiron CLONE --legis L [--horus H --package P] [--also NAME=CLONE]` | committed clones | lock files | a change to a pinned Patron |
| `contracts_gen.py` | Writes the Shared types and Typed ports tables as Python and TypeScript contracts | `contracts_gen.py SPEC.md OUTDIR` | spec | `OUTDIR/contracts/` | before the first code dispatch |
| `audit.py` | Ariadne's audit: witnesses, settled fields, at most one read-only worker, one ruling | `audit.py --out DIR --session DIR [--report report.json] [--ask CMD]` | stopped session, report | `audits/*.json`, a block in `report.md` | a stall, what survives the healing swarm, an edited gate, or the owner asking |
| `ts_nodes.mjs` | TypeScript parser half | used by `run_suite.py` and `locate.py` | `.ts` | outline, blank | |
| `export.py` | Ledger and summary | `export.py SESSION OUT` | session folder | JSON | after a run |
| `book.py` | Keyed book of operators, ports and edges; checks it; walks an output back to its pieces | `book.py build NODES STORE NS`, `mark STORE FILE`, `views BOOK VIEWS DIR`, `check-views BOOK VIEWS DIR`, `cut FILE KEY`, `check STORE`, `entry STORE NAME`, `parse STORE TEXT`, `walk STORE REF` | nodes | book, faults, gaps | when the book changes, and to trace a value |
| `legis.py` | Compile the instruction order | `legis.py MANIFEST` | manifest | positions | Horus |

Kept in Horus because it is the dispatcher itself: `legis_host.py`. Kept in Chiron:
`dispatch.py` (package check and line transport). Not generalized: a driver's task wording
for each operator and its mechanical positions; those remain host work.

`walk.py SESSION HASH` walks a run's recorded nodes (`SESSION/ast`) from an output hash back to the specification. It exits 1 and names the step when a node is missing or changed.
