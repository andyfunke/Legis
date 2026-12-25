# Component register

| Name | Responsibility |
|---|---|
| Chiron Constellation | Installs approved procedures and binds host capabilities. |
| Nexus | Receives a job admitted by Ada and returns supervisory control to Horus. |
| Horus | Control plane. Owns the dispatch buffer, job queue, continuation stack, program counters and worker leases. |
| Legis | Patron of instruction order. Owns the instruction book and expands programs. |
| Instruction book | Versioned operator registry, ordered programs, loop definitions, branches and guards in Legis.json. |
| Execution | Construction program from Admission through Delivery. |
| Healing | Child program for a diagnosed or suspected deficiency at a saved execution position. |
| Rail | Subordinate artifact produced by compiling one program against a specific population. A rail contains addressed instructions and dependency edges. |
| Job-epoch | A bounded undertaking such as Testgen, Build or Wiring. Build's lane for a feature follows that feature's Testgen lane without waiting for the others, and a handoff is wired as soon as both its features are built. |
| Jacquard epoch | A source-owned unit of construction that can participate in multiple jobs. |
| Position | One operator occurrence within an addressed lane. A new attempt preserves the position. |
| Ticket | Identity of one dispatch, including run, caller, position, attempt and current revisions. |
| Ada Lovelace | Interprets the active job, binds operands, orders dependencies, selects a guarded continuation and admits job completion. |
| Jacquard | Binds source duties, controls, owners, witnesses and recipient contracts. |
| Triple Hecate | Writes, once, the feature's test suite as English sentences. No other job calls it. |
| Trismegistus (Megistus) | Tests crossings in both directions and judges six gates on the current claim. |
| Janus | Resolves material rival interpretations. |
| Ariadne | Names the earliest supported divergence across the settled population and the epoch that owns it, at every cut, in Healing and when a run stops. Repairs nothing. |
| Run state (`run.json`) | Horus-owned session file holding live cursors, tickets and evidence references. |
| Receipts (`receipts/`) | One record for each step that Horus accepted: what was given, what came back and who read it. |
| Flash Healing | Horus commission for the smallest authorized correction at the responsible producer. |
| Wright Brothers | Preserves blocked continuations, owners and release conditions. |
| Supergit | Binds source revisions, lineage and integrity evidence. |
| Independent examiner | Exercises the assembled commission against independent controls. |
| Bound reader | Actual consuming operation at the named crossing. |
