# Book of operators

<!-- namespace book -->

Cut one entry with `book.py cut`, check them all with `book.py check`.

## Grammar

<!-- begin book:10012001000000000000@3a6d9142c142a5620d8884e04d60c3bf2aff3784edfd60fb9edf91a104488e64 -->
{"form":"triple hecate","kind":"rule","means":"hecate.expand, all three tiers, unless reduce is asked for.","name":"hecate-default","op":"hecate.expand","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9"}
<!-- end book:10012001000000000000 -->
<!-- begin book:10012002000000000000@d3d81453706ecf175f0e6b79cce50ae5dea2d7edcaa406ff629687dc9ef9afb7 -->
{"form":"triple hecate ... reduce","kind":"rule","means":"hecate.reduce as well; only with explicit authorization.","name":"hecate-reduce","op":"hecate.reduce","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9"}
<!-- end book:10012002000000000000 -->
<!-- begin book:10012003000000000000@0a738649b56b93d8eb948d1bac84647fff06af0c4d5041c60730b626122710d8 -->
{"form":"triple hecate inside a build","kind":"rule","means":"hecate.enumerate only.","name":"hecate-build","op":"hecate.enumerate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:15"}
<!-- end book:10012003000000000000 -->
<!-- begin book:10012004000000000000@e3abe8838143ef21f0f07118ef0c8f580107aca53c4eae8c8f52d63d22225d2e -->
{"form":"namespace:20hex@64hex","kind":"rule","means":"key@revision: the key names the item, the revision pins its content.","name":"reference","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:23"}
<!-- end book:10012004000000000000 -->
<!-- begin book:10012005000000000000@910b7894cff50d2a8415ada524905d60ce073dfedd7ae41e6baa125291ff0ffa -->
{"form":"@loop-name","kind":"rule","means":"A named run of operators in Legis.json that the compiler expands.","name":"rail-loop","src":"legis@4b6ac84:skills/legis/references/Legis.json:338"}
<!-- end book:10012005000000000000 -->
<!-- begin book:10012006000000000000@7ba03a22aa4514e0254e55e2355ebf908fcc996bdea226ad25cc93b61c188bbf -->
{"kind":"rule","means":"The upward way: return evidence or the earliest counterexample to the responsible premise.","name":"megistus ^","op":"megistus.up","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","subject":"megistus","token":"^"}
<!-- end book:10012006000000000000 -->
<!-- begin book:10012007000000000000@b5cb4da3f5f34b6cc43d1d59c4355f5375ddbdd6d79701abe677b80b36ebf725 -->
{"kind":"rule","means":"The downward way: send the bounded assignment or correction down.","name":"megistus v","op":"megistus.down","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","subject":"megistus","token":"v"}
<!-- end book:10012007000000000000 -->
<!-- begin book:10012008000000000000@e3fda6c07f2863582053248aadb868256bfc96bebb88b56577bbe7c3ee8b7712 -->
{"kind":"rule","means":"The upward way. Its match to reduce is UNCONFIRMED: the source says bidirectional enumeration and reduction and does not say which is up.","name":"triple hecate ^","op":"hecate.up","src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","subject":"triple hecate","token":"^"}
<!-- end book:10012008000000000000 -->
<!-- begin book:10012009000000000000@7ac91ec3c947361a20625ee2baeabc7b50a94693c1eb9510d66a6abb960e19a8 -->
{"kind":"rule","means":"The downward way. Its match to expand is UNCONFIRMED, for the same reason.","name":"triple hecate v","op":"hecate.down","src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","subject":"triple hecate","token":"v"}
<!-- end book:10012009000000000000 -->
<!-- begin book:1001200a000000000000@93a0518978b3c6b991d88421cc60b18c583bdce21b50383b1857d536d1acb537 -->
{"kind":"rule","means":"Expansion. Also what the bare name means.","name":"triple hecate expand","op":"hecate.expand","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9","subject":"triple hecate","token":"expand"}
<!-- end book:1001200a000000000000 -->
<!-- begin book:1001200b000000000000@56f1b00a11860c26ed546fb2e5d100ac1cbea621b1e10b0737cee17443cba050 -->
{"kind":"rule","means":"Reduction. Writing it is the explicit authorization it needs.","name":"triple hecate reduce","op":"hecate.reduce","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9","subject":"triple hecate","token":"reduce"}
<!-- end book:1001200b000000000000 -->
<!-- begin book:1001200c000000000000@92a689f641fdb595ed36d9ed780cb6809e57dccf2433f8febd92e80204f39932 -->
{"kind":"rule","means":"UNDEFINED: no Patron source defines this word.","name":"triple hecate investigate","op":null,"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9","subject":"triple hecate","token":"investigate"}
<!-- end book:1001200c000000000000 -->
<!-- begin book:1001200d000000000000@98fabb180dbb5525ed02c46c65a9f2c912e4e7691b0547283a8e0bcd58eaff84 -->
{"kind":"rule","max_rounds":4,"max_rounds_from":"our default, used when none is written","means":"Converge: repeat the steps written before it until one full round changes nothing.","name":"converge","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:175","subject":"*","token":"><","values":["converged","not converged: list what kept moving"]}
<!-- end book:1001200d000000000000 -->
<!-- begin book:1001200e000000000000@fdd7a9c191e4ab876ee200ae7a027f06cc450c00dc2e4fc6be3ab53a5bdc7fef -->
{"form":"megistus ^v><","kind":"rule","max_rounds":4,"max_rounds_from":"our default, used when none is written","name":"megistus ^v><","repeat":"run the steps in order, again and again. Stop as converged after a full round that changes nothing. Stop as not converged when max_rounds rounds have run and the last one still changed something","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","steps":["megistus.up","megistus.down"],"subject":"megistus","then":"converge","values":["converged","not converged: list what kept moving"]}
<!-- end book:1001200e000000000000 -->
<!-- begin book:1001200f000000000000@e5d93881ce6294d54cbec475598daafd7b11c782af13eb61010af7aa0d8c3e70 -->
{"form":"@plan","kind":"rule","means":"megistus.lower_plan megistus.up megistus.down megistus.plan","name":"loop-plan","src":"legis@4b6ac84:skills/legis/references/Legis.json:341"}
<!-- end book:1001200f000000000000 -->
<!-- begin book:10012010000000000000@4c4135dba4a1b83b7bc579be45b531bf6dd139ea497c52817a5ae8ce1c29c43f -->
{"form":"@code","kind":"rule","means":"megistus.lower_code megistus.up megistus.down megistus.code","name":"loop-code","src":"legis@4b6ac84:skills/legis/references/Legis.json:342"}
<!-- end book:10012010000000000000 -->
<!-- begin book:10012011000000000000@e2e337e0075f76f4dd7965cd93d03212e954a1fe16a673374036cda7f51d4f69 -->
{"form":"@wire","kind":"rule","means":"megistus.trace_wire megistus.up megistus.down megistus.wire_gate","name":"loop-wire","src":"legis@4b6ac84:skills/legis/references/Legis.json:343"}
<!-- end book:10012011000000000000 -->
<!-- begin book:10012012000000000000@5efc61276d48184e7ea4e3d0ac0b24ad1289e232d659c6e8cca2ac3689886b75 -->
{"form":"@root","kind":"rule","means":"megistus.root megistus.up megistus.down megistus.gates","name":"loop-root","src":"legis@4b6ac84:skills/legis/references/Legis.json:344"}
<!-- end book:10012012000000000000 -->
<!-- begin book:10012013000000000000@4e681e5763ecec31ebec8ccde12aa24bf88b2b64c585c7a0b5f2e5ca5e4cfec9 -->
{"form":"@repair","kind":"rule","means":"megistus.repair_premise megistus.up megistus.down megistus.gates","name":"loop-repair","src":"legis@4b6ac84:skills/legis/references/Legis.json:345"}
<!-- end book:10012013000000000000 -->
<!-- begin book:10012014000000000000@0a8a3c8055626fdb52869574fde468ebd8c6fe63fcaea9f84be0a42345a48f1c -->
{"form":"@reader","kind":"rule","means":"megistus.reader megistus.up megistus.down megistus.gates","name":"loop-reader","src":"legis@4b6ac84:skills/legis/references/Legis.json:346"}
<!-- end book:10012014000000000000 -->
<!-- begin book:10012015000000000000@35ecb7de4fc4f95be9ae9d56c7c78c753391d089ed33f1bf1339ede82d167d4d -->
{"form":"@join","kind":"rule","means":"megistus.join megistus.up megistus.down megistus.gates","name":"loop-join","src":"legis@4b6ac84:skills/legis/references/Legis.json:347"}
<!-- end book:10012015000000000000 -->

## Operators

<!-- begin book:10022001000000000000@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd -->
{"does":"Pick the one next move at a settled boundary.","kind":"op","name":"ada.checkpoint","patron":"Lovelace","src":"lovelace@ad7087a:skills/lovelace/SKILL.md:20"}
<!-- end book:10022001000000000000 -->
<!-- begin book:10022001200100000000@fba564f2815ce1f8300169969b680dcc9a3d5de97cc430e326893354a135d4c6 -->
{"kind":"in","name":"ada.checkpoint.instruction","op":"ada.checkpoint","src":"lovelace@ad7087a:skills/lovelace/SKILL.md:65","type":"position, ticket, predictions, allowance"}
<!-- end book:10022001200100000000 -->
<!-- begin book:10022001200200000000@3b69b3136674bfcd706b1d12f853e18b7c0fe76c2b02eadd34aeae297034ac8e -->
{"kind":"in","name":"ada.checkpoint.evidence","op":"ada.checkpoint","src":"lovelace@ad7087a:skills/lovelace/SKILL.md:20","type":"what settled since the last look"}
<!-- end book:10022001200200000000 -->
<!-- begin book:10022001200300000000@ef2e78ad6b5ae74350089520a9bb030aa79a0f399f5e933e33b4e123fb463470 -->
{"kind":"out","name":"ada.checkpoint.decision","op":"ada.checkpoint","src":"lovelace@ad7087a:skills/lovelace/SKILL.md:76","values":["dispatch","accept","repeat","heal","blocked","released","stall","material_rivals","terminal_hold","descendants_required"]}
<!-- end book:10022001200300000000 -->
<!-- begin book:10022002000000000000@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0 -->
{"does":"Say what happened when a run stops, from witnesses only. Never repairs.","kind":"op","name":"ariadne.audit","patron":"Ariadne","src":"ariadne@6931d30:skills/ariadne/SKILL.md:8"}
<!-- end book:10022002000000000000 -->
<!-- begin book:10022002200100000000@006c2a24d7575b22e76822b4f27dda5dced18f68cda6996acc4146ff2efd48e6 -->
{"kind":"in","name":"ariadne.audit.session","op":"ariadne.audit","outside":["horus"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"stopped session state"}
<!-- end book:10022002200100000000 -->
<!-- begin book:10022002200200000000@895cad8d03e07bd6e180c4480ff46b2ef47d8e4e3639c23d9160a01d457658b4 -->
{"kind":"in","name":"ariadne.audit.report","op":"ariadne.audit","src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"central report"}
<!-- end book:10022002200200000000 -->
<!-- begin book:10022002200300000000@24a70ca959ae2df9a4535c2f3721db5e36d147aef6c2957b5552f7a0ceefaf0c -->
{"kind":"in","name":"ariadne.audit.canaries","op":"ariadne.audit","src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"canary records"}
<!-- end book:10022002200300000000 -->
<!-- begin book:10022002200400000000@09661cb323bfd6f04f2a9009a56c03d4ae64f8e84ee06bdbd6292729d39ceeaa -->
{"kind":"in","name":"ariadne.audit.spec","op":"ariadne.audit","src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"spec slices"}
<!-- end book:10022002200400000000 -->
<!-- begin book:10022002200500000000@9d23f838ac16d38e02c95009c2510f8fd52bacf35acae0fb473e97fce7f99b80 -->
{"kind":"in","name":"ariadne.audit.ast","op":"ariadne.audit","outside":["horus"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"the keyed step nodes the run wrote, walked back to the specification"}
<!-- end book:10022002200500000000 -->
<!-- begin book:10022002200600000000@01efc2c72afa788937c0221ba0d3bdd0aa39e8e55a0b40a399beef793c151b3d -->
{"kind":"in","name":"ariadne.audit.asked","op":"ariadne.audit","outside":["owner"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:14","type":"the owner asking"}
<!-- end book:10022002200600000000 -->
<!-- begin book:10022002200700000000@19e4d8d8c92589e37f6957490c63225bafabb27b4055370c50e2da2adf5da99b -->
{"kind":"out","name":"ariadne.audit.state","op":"ariadne.audit","outside":["owner"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:29","values":["Running","Deadlocked","Dropped","Timed-Out-Unreconciled","Silent-Complete"]}
<!-- end book:10022002200700000000 -->
<!-- begin book:10022002200800000000@15250b057ac531b611708d6cd84666086df783cdbb3c76e117db5dc8cc209f53 -->
{"kind":"out","name":"ariadne.audit.canary_status","op":"ariadne.audit","outside":["owner"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:51","values":["Valid-Green","Valid-Red","Non-Discriminating","Stale","Blocked","Missing"]}
<!-- end book:10022002200800000000 -->
<!-- begin book:10022002200900000000@9899e6a5f21d11b037bad0e71f1ef926e24193ac701e24716f555302173dbce5 -->
{"kind":"out","name":"ariadne.audit.class","op":"ariadne.audit","outside":["owner"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:63","values":["Spec Hole (Undisclosed)","Spec Hole (Undetermined)","Regression (Direct)","Regression (Collateral)","Never-Built","Evidence Defect","Substrate Drift","Open"]}
<!-- end book:10022002200900000000 -->
<!-- begin book:10022002200a00000000@415d95eb2c08614e68b4a457514b618d45f07435b4e1086469d9401b2a0ed187 -->
{"kind":"out","name":"ariadne.audit.next_action","op":"ariadne.audit","outside":["owner","horus"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:109","values":["wait","revise spec","fix test","reopen and repair","fetch the named witness","the owner decides"]}
<!-- end book:10022002200a00000000 -->
<!-- begin book:10022002200b00000000@8113a4c72b887f3b0072438c1c96050f7df53a1009f731029758c2da98e960d9 -->
{"kind":"out","name":"ariadne.audit.ruling","op":"ariadne.audit","src":"ariadne@6931d30:skills/ariadne/SKILL.md:96","type":"the whole record"}
<!-- end book:10022002200b00000000 -->
<!-- begin book:10022003000000000000@3dce8f6ec17fe32ab6112187cf2accb479e88edf72e1ca50965bc86d9dbc5c8d -->
{"does":"Expected reads against actual reads at each consumption.","kind":"op","name":"canary.observe","patron":"Canary","src":"canary@7a5ff87:skills/canary/SKILL.md:13"}
<!-- end book:10022003000000000000 -->
<!-- begin book:10022003200100000000@913e74a17641743e783fcbdb2ec2c9568ba5614f89c1457f614083643d52b682 -->
{"kind":"in","name":"canary.observe.placement","op":"canary.observe","src":"canary@7a5ff87:skills/canary/SKILL.md:12","type":"producer, recipient, expected effect, revision"}
<!-- end book:10022003200100000000 -->
<!-- begin book:10022003200200000000@5506e6f97efa33b2dfddde4592c2ac857c94a3a473edd92e8a0db90c5fce70f5 -->
{"kind":"in","name":"canary.observe.read","op":"canary.observe","outside":["host"],"src":"canary@7a5ff87:skills/canary/SKILL.md:15","type":"exact bytes the real recipient read"}
<!-- end book:10022003200200000000 -->
<!-- begin book:10022003200300000000@defc3d81f4a940d7c6232a2b813156b757d8735e854fa632176cbfe0d61f1ef7 -->
{"kind":"out","name":"canary.observe.matrix","op":"canary.observe","src":"canary@7a5ff87:skills/canary/SKILL.md:20","type":"missing, failed, unexpected and qualified placements"}
<!-- end book:10022003200300000000 -->
<!-- begin book:10022004000000000000@98a4227345b7bc13e2e6ab0fe21eaa8ce26f3c08fad07f62d41fcd9a330e9db3 -->
{"does":"Verify and bind the pinned Patrons and the instruction book.","kind":"op","name":"chiron.install","patron":"Chiron","src":"chiron-constellation@e9c387e:skills/chiron-constellation/SKILL.md:8"}
<!-- end book:10022004000000000000 -->
<!-- begin book:10022004200100000000@3a0e96219b0f26393d9701825d6a46b5f185f4ec21204d05948335473d929d02 -->
{"kind":"in","name":"chiron.install.package","op":"chiron.install","outside":["owner"],"src":"chiron-constellation@e9c387e:skills/chiron-constellation/SKILL.md:8","type":"locked repositories at commits, with file hashes"}
<!-- end book:10022004200100000000 -->
<!-- begin book:10022004200200000000@12b860b77f89ea868db7fb94de41ad80e6172a68467c5056a61c5369725ceec2 -->
{"kind":"out","name":"chiron.install.universe","op":"chiron.install","src":"chiron-constellation@e9c387e:skills/chiron-constellation/SKILL.md:14","type":"active binding snapshot"}
<!-- end book:10022004200200000000 -->
<!-- begin book:10022005000000000000@ad0202cfc7edd553ddb8f49a6629a35596911a87911f954ab3e8a191177b3ae6 -->
{"does":"A fresh actor who produced nothing judges the finished artifact.","kind":"op","name":"examiner.independent","patron":"Horus","src":"horus@1481574:skills/horus/scripts/legis_host.py:36"}
<!-- end book:10022005000000000000 -->
<!-- begin book:10022005200100000000@93c098d3db41996aebb2447fff2e4006e75be82ed093f5c57d19f40c4ea4e6d2 -->
{"kind":"in","name":"examiner.independent.artifact","op":"examiner.independent","outside":["horus"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:36","type":"the assembled product and report"}
<!-- end book:10022005200100000000 -->
<!-- begin book:10022005200200000000@47218ba661566e51fd6072ba1abef19e05e332b18fb6efa8683e3815176816ed -->
{"kind":"out","name":"examiner.independent.report","op":"examiner.independent","outside":["horus"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:36","type":"verdict with an independent witness"}
<!-- end book:10022005200200000000 -->
<!-- begin book:10022006000000000000@beb7d4876eacf5784045122e0183dcea7f5d808ea0503c62ce0caf7678b04e1f -->
{"does":"Downward way. UNCONFIRMED whether this is expansion or runs inside each mode.","kind":"op","name":"hecate.down","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2"}
<!-- end book:10022006000000000000 -->
<!-- begin book:10022006200100000000@bd3f7079a9e80d94a6194e036bba33bea5f2ff8596181c14e469b0584e39a232 -->
{"kind":"in","name":"hecate.down.artifact","op":"hecate.down","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","type":"the thing worked on"}
<!-- end book:10022006200100000000 -->
<!-- begin book:10022006200200000000@519a3e9d6e5eb24a135fff39e3b43a13a68abd8dedbe79f1399275a7aa21f396 -->
{"kind":"out","name":"hecate.down.result","op":"hecate.down","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","type":"the artifact after this way"}
<!-- end book:10022006200200000000 -->
<!-- begin book:10022007000000000000@ac2689845cf7d09b613731946a15731f37e7fcf9baf624bf34792be71b603a16 -->
{"does":"Testgen only: list once the cases the tests must cover.","kind":"op","name":"hecate.enumerate","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:15"}
<!-- end book:10022007000000000000 -->
<!-- begin book:10022007200100000000@6ed9e2368412b1c92973520691d07c2f3ba956a79eb773c5c5b7d88f667e6ca2 -->
{"kind":"in","name":"hecate.enumerate.slice","op":"hecate.enumerate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:15","type":"one epoch spec slice"}
<!-- end book:10022007200100000000 -->
<!-- begin book:10022007200200000000@7a316a71a936c13345049361b98b5bd71a399fd3b6465dfdb1732879781b27eb -->
{"kind":"out","name":"hecate.enumerate.case_list","op":"hecate.enumerate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:15","type":"bounded case tree, each leaf naming a spec line"}
<!-- end book:10022007200200000000 -->
<!-- begin book:10022008000000000000@b67a40826f1508db5bdf73fdc8379918399f5723462c94a489593e4592c017a1 -->
{"does":"Expansion, the default mode: is everything required present, supported and current.","kind":"op","name":"hecate.expand","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9"}
<!-- end book:10022008000000000000 -->
<!-- begin book:10022008200100000000@c0645912abc76a8aa87b491084423ea3b62e9c2359be48e5da84829891a37d72 -->
{"kind":"in","name":"hecate.expand.charter","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:75","type":"scope, sources, predicates, authority, bounds, stop policy"}
<!-- end book:10022008200100000000 -->
<!-- begin book:10022008200200000000@523621ec684f0ae818c784c5a054f3916af0483817b9fce081bfb866116bfe48 -->
{"kind":"in","name":"hecate.expand.artifact","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:59","type":"the thing to expand"}
<!-- end book:10022008200200000000 -->
<!-- begin book:10022008200300000000@57f7cde199444c581eb2e8d78579cd09ef2205ef67970bf7c2189a26aa36f44d -->
{"kind":"out","name":"hecate.expand.artifact","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:200","type":"the artifact in its natural form"}
<!-- end book:10022008200300000000 -->
<!-- begin book:10022008200400000000@0919134640e5e3c4931c3572915dc1904fe3ef3fa686b297d0dd493830d0807b -->
{"kind":"out","name":"hecate.expand.outcome","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:183","values":["CONVERGED_AT_SCOPE","BOUNDED_HANDOFF","BLOCKED","BUDGET_STOP","STAGNATION","OSCILLATION","EMPTY_SCOPE","INTEGRITY_FAILURE"]}
<!-- end book:10022008200400000000 -->
<!-- begin book:10022008200500000000@ca69cf84e1d3e13d71eb45629439c1766fdc9f63bfab79fc48dee6ea379a3ffa -->
{"kind":"out","name":"hecate.expand.ledger","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:200","type":"registry, receipts, correspondence, residuals"}
<!-- end book:10022008200500000000 -->
<!-- begin book:10022009000000000000@e505993dbf31729273a7d96a4558524cfcd226cc228c598a51155cfed393bab8 -->
{"does":"Reduction: can anything be removed, merged or rebuilt more cheaply. Needs authorization.","kind":"op","name":"hecate.reduce","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9"}
<!-- end book:10022009000000000000 -->
<!-- begin book:10022009200100000000@e3ae33d4594b161bf9536b3962bc43c37c67e808ad068e0521868b6055eff8c7 -->
{"kind":"in","name":"hecate.reduce.artifact","op":"hecate.reduce","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:59","type":"the parent artifact"}
<!-- end book:10022009200100000000 -->
<!-- begin book:10022009200200000000@5ab4c885a2555ca7a562e48282c694d090994c307741cb6b6acafe4bc28c36c3 -->
{"kind":"in","name":"hecate.reduce.preservation","op":"hecate.reduce","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:87","type":"preservation obligations and cost ordering"}
<!-- end book:10022009200200000000 -->
<!-- begin book:10022009200300000000@e8c1857c1111d71834d84430254ac60c58f068e4a1f95738562a6cf1eb7ef4dd -->
{"kind":"in","name":"hecate.reduce.authorization","op":"hecate.reduce","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9","values":["given","absent"]}
<!-- end book:10022009200300000000 -->
<!-- begin book:10022009200400000000@55196f9f3169de72105e273f0c79a05b0072f9ec3defe1b10fe2dc08b7a8bc92 -->
{"kind":"out","name":"hecate.reduce.candidate","op":"hecate.reduce","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:131","type":"reduced artifact with tombstones"}
<!-- end book:10022009200400000000 -->
<!-- begin book:1002200a000000000000@0a0becb2cf92358cacb436f2e1c6e11d3ed94b6177c9ced694da1248b9f22032 -->
{"does":"Upward way. UNCONFIRMED whether this is reduction or runs inside each mode.","kind":"op","name":"hecate.up","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2"}
<!-- end book:1002200a000000000000 -->
<!-- begin book:1002200a200100000000@ea853b29061f31f32f802c2cf735b135286225f15927231dfe9bf0598ae70543 -->
{"kind":"in","name":"hecate.up.artifact","op":"hecate.up","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","type":"the thing worked on"}
<!-- end book:1002200a200100000000 -->
<!-- begin book:1002200a200200000000@6bbe963f285b2ef0d9afe5b395ee53fb9cc3c8c3aea58302bc2dccfc7549a586 -->
{"kind":"out","name":"hecate.up.result","op":"hecate.up","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","type":"the artifact after this way"}
<!-- end book:1002200a200200000000 -->
<!-- begin book:1002200b000000000000@aa8e22a35032c797ae6df0de433c4f570923f501792958e673332f6b711d3c73 -->
{"does":"Carry an Ariadne ruling out: send it to its recipient, bar repair while it holds, reopen dependent claims.","kind":"op","name":"horus.audit_ruling","patron":"Horus","src":"horus@1481574:skills/horus/scripts/legis_host.py:1209"}
<!-- end book:1002200b000000000000 -->
<!-- begin book:1002200b200100000000@c326a9dda6eaac98d4ac01c2d73fa2b043d178084e5ed960a1b45b1c438b047d -->
{"kind":"in","name":"horus.audit_ruling.record","op":"horus.audit_ruling","src":"horus@1481574:skills/horus/scripts/legis_host.py:1209","type":"ruling record"}
<!-- end book:1002200b200100000000 -->
<!-- begin book:1002200b200200000000@f62b9f68d1c40659286bd23277ecf30b216fb5d99abdafcc1819a06802b0a43a -->
{"kind":"out","name":"horus.audit_ruling.allowed","op":"horus.audit_ruling","src":"horus@1481574:skills/horus/scripts/legis_host.py:646","values":["true","false"]}
<!-- end book:1002200b200200000000 -->
<!-- begin book:1002200b200300000000@91ce2516ff2825cc5f1c2adec092c2f9c349edcccef19d57f5de1ade6d4634a8 -->
{"kind":"out","name":"horus.audit_ruling.mail","op":"horus.audit_ruling","outside":["owner","host"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:1209","type":"the next action, to the named recipient"}
<!-- end book:1002200b200300000000 -->
<!-- begin book:1002200c000000000000@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b -->
{"does":"Send one position to its worker with its own slice, and take the return.","kind":"op","name":"horus.dispatch","patron":"Horus","src":"horus@1481574:skills/horus/scripts/legis_host.py:864"}
<!-- end book:1002200c000000000000 -->
<!-- begin book:1002200c200100000000@4bfbaf5b22a2a3bc9e44bda6f8c0c89f93512cc9c0f1c2f33c19081e802ef405 -->
{"kind":"in","name":"horus.dispatch.rail","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:864","type":"compiled positions"}
<!-- end book:1002200c200100000000 -->
<!-- begin book:1002200c200200000000@4a3aefc1057d6141dfa5580fc44abae08a766e7d62de19f4ab976ecfea8ad719 -->
{"kind":"in","name":"horus.dispatch.universe","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:864","type":"bound Patrons"}
<!-- end book:1002200c200200000000 -->
<!-- begin book:1002200c200300000000@d258053645935a17711d520e76efbbf9f40515782c8ca91114aab647a8f71dce -->
{"kind":"in","name":"horus.dispatch.packets","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:256","type":"keyed slices by epoch"}
<!-- end book:1002200c200300000000 -->
<!-- begin book:1002200c200400000000@d62acdedc5eb786bdae33627e4a384fff7d9700d2f587f80abfc432a80323e28 -->
{"kind":"in","name":"horus.dispatch.decision","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:936","type":"continuation decision"}
<!-- end book:1002200c200400000000 -->
<!-- begin book:1002200c200500000000@33ae8f7ece45efb1a57cbbedae0b52e4be0596cd509a65d5ecc7b2e9fde60e4b -->
{"kind":"out","name":"horus.dispatch.frame","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:873","type":"ticket, address, attempt, inputs, slice"}
<!-- end book:1002200c200500000000 -->
<!-- begin book:1002200c200600000000@8b71810e6ea59c8da4bb5c57d9b65744f8d16245b4f1a8251645ff35f59c0faf -->
{"kind":"out","name":"horus.dispatch.keys","op":"horus.dispatch","outside":["host"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:835","type":"script, slice and doctrine keys each call held"}
<!-- end book:1002200c200600000000 -->
<!-- begin book:1002200c200700000000@fc3e324f5137279c752b64691eda290e78a323c59709ff8ebb963f0e325d6ba3 -->
{"kind":"out","name":"horus.dispatch.note","op":"horus.dispatch","outside":["owner"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:726","type":"plain line in the run record"}
<!-- end book:1002200c200700000000 -->
<!-- begin book:1002200d000000000000@8201812ed7621205434acff7a616b0ed8045e7245b86dd8367c2c663e4126cdb -->
{"does":"Flash Healing: the smallest correction at the owning epoch.","kind":"op","name":"horus.heal","patron":"Horus","src":"horus@1481574:skills/horus/scripts/legis_host.py:1325"}
<!-- end book:1002200d000000000000 -->
<!-- begin book:1002200d200100000000@a4f2252c00dd45904cc3277a7ca4a93b559fbba99b6815d7beddeb6b7bf3e077 -->
{"kind":"in","name":"horus.heal.finding","op":"horus.heal","src":"horus@1481574:skills/horus/scripts/legis_host.py:1325","type":"finding with owner and readers"}
<!-- end book:1002200d200100000000 -->
<!-- begin book:1002200d200200000000@3ce06f82116d0d89746672d473471f2a4826dfcaffac287bc793753b7503dcae -->
{"kind":"in","name":"horus.heal.ruling","op":"horus.heal","src":"horus@1481574:skills/horus/scripts/legis_host.py:1268","values":["allowed","not allowed"]}
<!-- end book:1002200d200200000000 -->
<!-- begin book:1002200d200300000000@9e75e48a338e7f2227402802fe877e2c54a070d5b26e4fae66a5cb6715adfa8f -->
{"kind":"out","name":"horus.heal.revision","op":"horus.heal","src":"horus@1481574:skills/horus/scripts/legis_host.py:1356","type":"new current revision of the owner epoch"}
<!-- end book:1002200d200300000000 -->
<!-- begin book:1002200e000000000000@6d6ae73aa6ae6067240ef2479f77fef07e491574ef3429970521061feddf7ac7 -->
{"does":"Central report: every test, blank run and wiring check, one report.","kind":"op","name":"horus.run_suite","patron":"Legis script","src":"legis@4b6ac84:skills/legis/scripts/report.py:1"}
<!-- end book:1002200e000000000000 -->
<!-- begin book:1002200e200100000000@d1b7a62ea560c0feaa38d164ddea822c908927f6044468d6e8443bf59371dcaa -->
{"kind":"in","name":"horus.run_suite.tests","op":"horus.run_suite","src":"legis@4b6ac84:skills/legis/scripts/report.py:1","type":"frozen tests"}
<!-- end book:1002200e200100000000 -->
<!-- begin book:1002200e200200000000@f47125a7b4857d0d0380e4f93098abbf40e6f2854848ab6ac77f2924a8221a6f -->
{"kind":"in","name":"horus.run_suite.source","op":"horus.run_suite","src":"legis@4b6ac84:skills/legis/scripts/report.py:1","type":"code under test"}
<!-- end book:1002200e200200000000 -->
<!-- begin book:1002200e200300000000@1ffc6f2110bb7307fb2228c244a01dfd60cf08538677573037eef2c49184069f -->
{"kind":"in","name":"horus.run_suite.plan","op":"horus.run_suite","outside":["host"],"src":"legis@4b6ac84:skills/legis/scripts/report.py:18","type":"features, modules, edges"}
<!-- end book:1002200e200300000000 -->
<!-- begin book:1002200e200400000000@4ce045525f681bc874f35b029ebb6657bf8263d6a86af1c55337af232712ce92 -->
{"kind":"out","name":"horus.run_suite.report","op":"horus.run_suite","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/report.py:529","type":"rows with status green, red, hollow or not_run"}
<!-- end book:1002200e200400000000 -->
<!-- begin book:1002200e200500000000@499e296bff1d672d74174c17c1871f0f8cef9760df78c7cd137da6d68f615ecf -->
{"kind":"out","name":"horus.run_suite.red","op":"horus.run_suite","src":"legis@4b6ac84:skills/legis/scripts/report.py:3","type":"failing test, error and code it touches"}
<!-- end book:1002200e200500000000 -->
<!-- begin book:1002200e200600000000@c647368b0efbfcbb9db8643a53f006d03679e4c5861cfb89b1c68c1346b76949 -->
{"kind":"out","name":"horus.run_suite.canaries","op":"horus.run_suite","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/report.py:12","values":["red","missing","changed"]}
<!-- end book:1002200e200600000000 -->
<!-- begin book:1002200f000000000000@bc9020dd6295b790ef97ca567fdca63f81ca41dc3a4ab55a2a313347c5c96c0a -->
{"does":"Find the failing function, try small patches, keep one that passes.","kind":"op","name":"horus.spot_heal","patron":"Legis script","src":"legis@4b6ac84:skills/legis/scripts/spot_heal.py:1"}
<!-- end book:1002200f000000000000 -->
<!-- begin book:1002200f200100000000@b661e82df56f2c0df0e48b5a24ae005b7cb9584aea42473c93e929bf4520b534 -->
{"kind":"in","name":"horus.spot_heal.red","op":"horus.spot_heal","src":"legis@4b6ac84:skills/legis/scripts/spot_heal.py:1","type":"failing test and error"}
<!-- end book:1002200f200100000000 -->
<!-- begin book:1002200f200200000000@fdbf7e8f8628b9d1c51884b9c5842b90d3628cdbeeb733b9ca7a378d784a7cf1 -->
{"kind":"out","name":"horus.spot_heal.status","op":"horus.spot_heal","src":"legis@4b6ac84:skills/legis/scripts/spot_heal.py:13","values":["healed","set_aside","no_node"]}
<!-- end book:1002200f200200000000 -->
<!-- begin book:1002200f200300000000@1e934d85ad80879ce3d37a62e7e3a089f04b612e7777dbe9554d10ec4846e7e4 -->
{"kind":"out","name":"horus.spot_heal.patched","op":"horus.spot_heal","src":"legis@4b6ac84:skills/legis/scripts/spot_heal.py:4","type":"the one replaced function"}
<!-- end book:1002200f200300000000 -->
<!-- begin book:10022010000000000000@0ec23a0052cc3db94e422b6a7fec5976b5e856232b03a2a8be427fbe2b7d4cb0 -->
{"does":"State what would count as the promise being kept, both directions.","kind":"op","name":"jacquard.rubric","patron":"Jacquard","src":"Jacquard@5fa4a93:skills/jacquard/SKILL.md:12"}
<!-- end book:10022010000000000000 -->
<!-- begin book:10022010200100000000@586c50e2de6d37c665f2c0cac670e46c48da7a27cd8a4211ef4a029848a18dcd -->
{"kind":"in","name":"jacquard.rubric.commission","op":"jacquard.rubric","outside":["owner"],"src":"Jacquard@5fa4a93:skills/jacquard/SKILL.md:12","type":"literal source, revision, amendments"}
<!-- end book:10022010200100000000 -->
<!-- begin book:10022010200200000000@6d4081f824afea2e0ae4c5cd07474b00f6683b01b28bdadf3f78c893cdc06c3d -->
{"kind":"out","name":"jacquard.rubric.rows","op":"jacquard.rubric","src":"Jacquard@5fa4a93:skills/jacquard/SKILL.md:49","values":["satisfied","contradicted","open","inapplicable"]}
<!-- end book:10022010200200000000 -->
<!-- begin book:10022011000000000000@97c1fc15f2ad978759286c8ae6598de8db93cdaee4c1e0856796d876616b3145 -->
{"does":"Rival readings that change a decision: shared work and one telling check.","kind":"op","name":"janus.compare","patron":"Janus","src":"janus@20d8e39:skills/janus/SKILL.md:10"}
<!-- end book:10022011000000000000 -->
<!-- begin book:10022011200100000000@5f9b4c8ece9df546fa2fe7a6e1506b28257739d0e0e00f42b62a76c37d92d002 -->
{"kind":"in","name":"janus.compare.frame","op":"janus.compare","outside":["owner","horus"],"src":"janus@20d8e39:skills/janus/SKILL.md:14","type":"choice, authority, rules, rival worlds, observations"}
<!-- end book:10022011200100000000 -->
<!-- begin book:10022011200200000000@73d1cf0c89b48d2f0545fd8056d794a70b31c14b075b736eb811ceb43009960f -->
{"kind":"out","name":"janus.compare.ruling","op":"janus.compare","outside":["horus"],"src":"janus@20d8e39:skills/janus/SKILL.md:28","values":["bounded","gap","conflict","no-survivor"]}
<!-- end book:10022011200200000000 -->
<!-- begin book:10022012000000000000@d1f73da642542964afae24b922b1bc01c4e24ce2080893654312d36d3d7de15b -->
{"does":"Split a specification into keyed pieces; give each epoch only what it reaches.","kind":"op","name":"legis.admit","patron":"Legis","src":"legis@4b6ac84:skills/legis/scripts/slices.py:1"}
<!-- end book:10022012000000000000 -->
<!-- begin book:10022012200100000000@b5822e4c5918a7df2c735c3a7cd953090ebf34244419403828b352be25af6a47 -->
{"kind":"in","name":"legis.admit.spec","op":"legis.admit","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/slices.py:1","type":"markdown specification bytes"}
<!-- end book:10022012200100000000 -->
<!-- begin book:10022012200200000000@27bb95cb0886d5c8f8f779e87488dc69a38fd85c03f823a037bec4924ebc32ba -->
{"kind":"in","name":"legis.admit.cite","op":"legis.admit","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/slices.py:11","type":"cited specification, when the spec cites one"}
<!-- end book:10022012200200000000 -->
<!-- begin book:10022012200300000000@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64 -->
{"kind":"out","name":"legis.admit.slice","op":"legis.admit","src":"legis@4b6ac84:skills/legis/scripts/slices.py:355","type":"key@revision list for one epoch and its text"}
<!-- end book:10022012200300000000 -->
<!-- begin book:10022012200400000000@79bb25d80b01a9f2678ef2a4d50facdabc4321875017467ded8adab6a11ca3f6 -->
{"kind":"out","name":"legis.admit.gaps","op":"legis.admit","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/slices.py:222","type":"list of reasons not to dispatch; empty admits"}
<!-- end book:10022012200400000000 -->
<!-- begin book:10022013000000000000@31e2859e41439eccebb1111152be64793469bab88addec1d1a6f16089f9168b1 -->
{"does":"Expand the instruction book against one population into an ordered rail.","kind":"op","name":"legis.compile","patron":"Legis","src":"legis@4b6ac84:skills/legis/scripts/legis.py:1"}
<!-- end book:10022013000000000000 -->
<!-- begin book:10022013200100000000@7a8139ebb507c2021e0f7d4f533669557e8a8a1f122836035c14fb8d9cc194c2 -->
{"kind":"in","name":"legis.compile.manifest","op":"legis.compile","outside":["host"],"src":"legis@4b6ac84:skills/legis/scripts/legis.py:25","type":"commission, authority, execution, cards, crossings"}
<!-- end book:10022013200100000000 -->
<!-- begin book:10022013200200000000@1775c7d9f876670fa33a08a1bca6266bd2fe803defcc3e622c0c40d4d3839556 -->
{"kind":"in","name":"legis.compile.book","op":"legis.compile","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/legis.py:8","type":"Legis.json"}
<!-- end book:10022013200200000000 -->
<!-- begin book:10022013200300000000@ad1a104afd7a41f8289959694e851a406401fea4f569c7bad1a02404d2957cdb -->
{"kind":"out","name":"legis.compile.rail","op":"legis.compile","src":"legis@4b6ac84:skills/legis/scripts/legis.py:40","type":"addressed instructions with prerequisites"}
<!-- end book:10022013200300000000 -->
<!-- begin book:10022014000000000000@8af97e9ff6ec111681fe4b585dca15a989d77cd26a1a4aa23db57817716f3b07 -->
{"does":"Downward: send the bounded assignment or smallest correction and reopen affected readers.","kind":"op","name":"megistus.down","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65"}
<!-- end book:10022014000000000000 -->
<!-- begin book:10022014200100000000@8de9e845f7c7f96bc8f996a1b0968b3fa04fe44e8b4e0c5d5f396949e4e368a4 -->
{"kind":"in","name":"megistus.down.counterexample","op":"megistus.down","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"counterexample from the upward way"}
<!-- end book:10022014200100000000 -->
<!-- begin book:10022014200200000000@0b20c5693a9d0dcd974897dc52aee6cdffed2fc104871b835ef9eebf8eb6fed8 -->
{"kind":"out","name":"megistus.down.correction","op":"megistus.down","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"corrected assignment or candidate"}
<!-- end book:10022014200200000000 -->
<!-- begin book:10022015000000000000@7a55978cfd0cc9f69577dbe42cfc94e8549d786bd2ca19dbfcdd9933808f792c -->
{"does":"Six judgments on one claim, up and down. Read-only.","kind":"op","name":"megistus.judge","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18"}
<!-- end book:10022015000000000000 -->
<!-- begin book:10022015200100000000@0ade26d2d45452c271c92fad1b2ce207424c0cce887c7f4c732f01a6432b76c3 -->
{"kind":"in","name":"megistus.judge.claim","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","type":"one bounded claim with its evidence"}
<!-- end book:10022015200100000000 -->
<!-- begin book:10022015200200000000@ddb77b583383eb8077d4ff092083970b0ff64d407af5e4a6f72daa74b77ba9cf -->
{"kind":"out","name":"megistus.judge.G1-necessity","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:10022015200200000000 -->
<!-- begin book:10022015200300000000@87b1ac6a5b1873cf68bbcb40dca4e94310eb3f497538c120978bc6f6e0437359 -->
{"kind":"out","name":"megistus.judge.G2-sufficiency","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:10022015200300000000 -->
<!-- begin book:10022015200400000000@76e306597d54989f99711a49746fb016bf73c737b6abbdb43ebb8946aa5eafb5 -->
{"kind":"out","name":"megistus.judge.G3-discrimination","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:10022015200400000000 -->
<!-- begin book:10022015200500000000@36e76e35d4b4114e05ff88d90aec370c8ceec9a3abaca6b695acbd64ff35b364 -->
{"kind":"out","name":"megistus.judge.G4-composition","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:10022015200500000000 -->
<!-- begin book:10022015200600000000@46822a388d1aa4f388b251a334117b8ae842e4019ade8a848441cd063544a844 -->
{"kind":"out","name":"megistus.judge.G5-reconstruction","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:10022015200600000000 -->
<!-- begin book:10022015200700000000@971dece67c457bf4875e9f0c8671d72300603e913be0cbd5743ca9860b3ee996 -->
{"kind":"out","name":"megistus.judge.G6-closure","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:10022015200700000000 -->
<!-- begin book:10022015200800000000@628c0773880571a2a2ae153fecce7d668b5eb7765383a4f78c56f70a21de7418 -->
{"kind":"out","name":"megistus.judge.notes","op":"megistus.judge","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","type":"what failed, naming test, file and line"}
<!-- end book:10022015200800000000 -->
<!-- begin book:10022016000000000000@7724f1fc266bccc9578fa958e81f0ab6e6f4a65db9ae56bd66f98af075ff4af4 -->
{"does":"Lower to pseudocode and code against the frozen tests.","kind":"op","name":"megistus.lower","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:15"}
<!-- end book:10022016000000000000 -->
<!-- begin book:10022016200100000000@1be98eb93ea83f0a5c8accdfad5699c8f670a1807bc2ff18f753a647a4bd0359 -->
{"kind":"in","name":"megistus.lower.slice","op":"megistus.lower","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:15","type":"one epoch spec slice"}
<!-- end book:10022016200100000000 -->
<!-- begin book:10022016200200000000@18a53261477b4985bd0e995a82d05add49dd7e6776c5c55274cb7242b77241a8 -->
{"kind":"in","name":"megistus.lower.tests","op":"megistus.lower","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:15","type":"frozen tests"}
<!-- end book:10022016200200000000 -->
<!-- begin book:10022016200300000000@cd39bc26db990294a46ca2b63a9d93e10c4a42769d2e7d27e9bc6a280edef3f0 -->
{"kind":"out","name":"megistus.lower.code","op":"megistus.lower","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:15","type":"implementation files"}
<!-- end book:10022016200300000000 -->
<!-- begin book:10022017000000000000@5b02adc8df7e8a11d83bff2b1c495f9fe49c38d47c54c7f7ab35d146102432e1 -->
{"does":"Fix only what the failed judgments name; never the judge.","kind":"op","name":"megistus.repair","patron":"Trismegistus","src":"legis@4b6ac84:skills/legis/references/PROCEDURE.md:26"}
<!-- end book:10022017000000000000 -->
<!-- begin book:10022017200100000000@69d2d8f4ff7b11d6e70a17302817c7b6648b16198bd9626e8cc47a929c641e54 -->
{"kind":"in","name":"megistus.repair.failure","op":"megistus.repair","src":"legis@4b6ac84:skills/legis/references/PROCEDURE.md:26","type":"failed judgments and notes"}
<!-- end book:10022017200100000000 -->
<!-- begin book:10022017200200000000@1a571ba85121bf30adf66d07694932273940db6cc2d57258e4ba4a0d87651a96 -->
{"kind":"out","name":"megistus.repair.changed","op":"megistus.repair","src":"legis@4b6ac84:skills/legis/references/PROCEDURE.md:26","type":"files changed"}
<!-- end book:10022017200200000000 -->
<!-- begin book:10022018000000000000@1030075674b41aa1735af5fddef400d2bb98a661701678340c9c36e4a1551a2b -->
{"does":"Derive executable tests before any candidate code.","kind":"op","name":"megistus.testgen","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:14"}
<!-- end book:10022018000000000000 -->
<!-- begin book:10022018200100000000@de3dd3e7e112628afbd2e79fcb5dcd71a4ebb53c988e9014cc1b8f420003bd2a -->
{"kind":"in","name":"megistus.testgen.slice","op":"megistus.testgen","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:14","type":"one epoch spec slice"}
<!-- end book:10022018200100000000 -->
<!-- begin book:10022018200200000000@45eca84b02970624f5f563c5783ab9788d97bab483f365c0236cf51a1dbb1f65 -->
{"kind":"in","name":"megistus.testgen.case_list","op":"megistus.testgen","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:14","type":"bounded case tree"}
<!-- end book:10022018200200000000 -->
<!-- begin book:10022018200300000000@12cfa7ab56e44cf53c9edc5c480be04d52b004d1cf3fe5b6e22d99428a1c58a1 -->
{"kind":"out","name":"megistus.testgen.tests","op":"megistus.testgen","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:14","type":"frozen test files and independent oracle"}
<!-- end book:10022018200300000000 -->
<!-- begin book:10022019000000000000@622e0401372b6d572228c990b26f0bfcae895c4a13c1976cd4394f2b8c3fa5eb -->
{"does":"Upward: check what was actually produced and return evidence or the earliest counterexample.","kind":"op","name":"megistus.up","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65"}
<!-- end book:10022019000000000000 -->
<!-- begin book:10022019200100000000@94b35c95a14edcea19395ec6b7fc45f2724144c86117fe69afbdac97440297ce -->
{"kind":"in","name":"megistus.up.claim","op":"megistus.up","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"candidate with its observed effects"}
<!-- end book:10022019200100000000 -->
<!-- begin book:10022019200200000000@f1e17fb1708a0d564eb3ecd1944635b09ee7efb4ca9c34ee7bbb185262dd1031 -->
{"kind":"out","name":"megistus.up.counterexample","op":"megistus.up","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"earliest counterexample, sent to the responsible premise"}
<!-- end book:10022019200200000000 -->
<!-- begin book:10022019200300000000@b327d84ca4be11d35f21c0ac09c4a306f69254353de53be3ec92235c6a1a7cba -->
{"kind":"out","name":"megistus.up.support","op":"megistus.up","outside":["owner"],"src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"evidence that the claim holds"}
<!-- end book:10022019200300000000 -->
<!-- begin book:1002201a000000000000@232a8fba115719959a6c04f4f5b1cc9c4f86f56396023cee6453c503373fc12f -->
{"does":"Earliest supported divergence over the whole settled population.","kind":"op","name":"reaper.inquire","patron":"Reaper","src":"reaper@95832e2:skills/reaper/SKILL.md:12"}
<!-- end book:1002201a000000000000 -->
<!-- begin book:1002201a200100000000@91b223fab8ef17c45a36eb26f7cbcd26c0f5f6cf88bf6a833e7aead94df4af12 -->
{"kind":"in","name":"reaper.inquire.matrix","op":"reaper.inquire","src":"reaper@95832e2:skills/reaper/SKILL.md:12","type":"complete observation matrix"}
<!-- end book:1002201a200100000000 -->
<!-- begin book:1002201a200200000000@b31d900e0dceb825aceaf7575dc6efa2d8b9021de0f5178d163bee8637794f28 -->
{"kind":"in","name":"reaper.inquire.ruling","op":"reaper.inquire","src":"reaper@95832e2:skills/reaper/SKILL.md:15","type":"an Ariadne ruling, when one exists"}
<!-- end book:1002201a200200000000 -->
<!-- begin book:1002201a200300000000@8924a1aba43e2fe4a319f5ef915c339ca1c85ca31a74ada7e3d9d21e44ffb7a2 -->
{"kind":"out","name":"reaper.inquire.finding","op":"reaper.inquire","src":"reaper@95832e2:skills/reaper/SKILL.md:18","type":"smallest corrective proposal with owner and keys"}
<!-- end book:1002201a200300000000 -->
<!-- begin book:1002201b000000000000@8ba7b0c1ad656fec17e5ab91b8c16a7f52216613234911771655427815997945 -->
{"does":"Commit an approved passing patch once, with its receipt.","kind":"op","name":"supergit.complete","patron":"Supergit","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:102"}
<!-- end book:1002201b000000000000 -->
<!-- begin book:1002201b200100000000@c5822368df87171eaebbd7c8a98f88ca08a0f9bb25b5d4ef236132df0c7647d5 -->
{"kind":"in","name":"supergit.complete.contract","op":"supergit.complete","outside":["owner","host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:92","type":"approved contract and passing receipt"}
<!-- end book:1002201b200100000000 -->
<!-- begin book:1002201b200200000000@5fc2c6fc05d76c7a080d30c37b482ca083b8e9d342cd5cf8729d87c32c9c6999 -->
{"kind":"out","name":"supergit.complete.commit","op":"supergit.complete","outside":["owner"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:102","type":"commit whose trailers carry the receipt"}
<!-- end book:1002201b200200000000 -->
<!-- begin book:1002201c000000000000@6875cc96560c3e3558d4b44a02f4445ab4ba5e494595cbbc6ea1da3004d0114a -->
{"does":"Make the stable key and content revision every node carries.","kind":"op","name":"supergit.mint","patron":"Supergit","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:10"}
<!-- end book:1002201c000000000000 -->
<!-- begin book:1002201c200100000000@f60b7890ac89f10ce43e7dfb910f42fbb773acaa699c3fbc3aea4332cd6d6c33 -->
{"kind":"in","name":"supergit.mint.tuple","op":"supergit.mint","outside":["host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:15","type":"namespace, kind, slug"}
<!-- end book:1002201c200100000000 -->
<!-- begin book:1002201c200200000000@4ef05749f333b5271572b8de5ce26717a960849fa5f2baedbad5cd9e1786ce84 -->
{"kind":"in","name":"supergit.mint.payload","op":"supergit.mint","outside":["host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:17","type":"exact bytes or canonical JSON"}
<!-- end book:1002201c200200000000 -->
<!-- begin book:1002201c200300000000@83f7f0e86efb239d6b0145d71462e9495c5afff0c6a9f605116611de97cbec00 -->
{"kind":"out","name":"supergit.mint.ref","op":"supergit.mint","outside":["host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:23","type":"key@revision"}
<!-- end book:1002201c200300000000 -->
<!-- begin book:1002201d000000000000@8bf6c21daa4af3415ea9b1a71f0ad4de56e07e9fccab4714b27fa8e10798ce51 -->
{"does":"Index design, spec and Python symbols as keyed nodes for one epoch.","kind":"op","name":"supergit.scan","patron":"Supergit","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141"}
<!-- end book:1002201d000000000000 -->
<!-- begin book:1002201d200100000000@75d8dd9ddfa2abf2f4e2c6b98b43a34fb80c8dfe64f6f72d733952eef522999c -->
{"kind":"in","name":"supergit.scan.inputs","op":"supergit.scan","outside":["owner","host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141","type":"design, spec and source files, with a parent snapshot"}
<!-- end book:1002201d200100000000 -->
<!-- begin book:1002201d200200000000@4a19c5b03e79e5d27c9d5739de38af45188f9cfbcde9c112468ea84fcd590cce -->
{"kind":"out","name":"supergit.scan.epoch","op":"supergit.scan","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141","type":"snapshot of nodes with up and down links"}
<!-- end book:1002201d200200000000 -->
<!-- begin book:1002201e000000000000@36013fcd9e019897a3f9a8c44ab6a53d8c57becc531c10c7de6a59d858f175dc -->
{"does":"Follow links up or down from one node in a snapshot.","kind":"op","name":"supergit.trace","patron":"Supergit","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141"}
<!-- end book:1002201e000000000000 -->
<!-- begin book:1002201e200100000000@4ae4ca4d63f6cfca10f742addd7b9d9ebc0a5c395ce7ddb7c425e8f717634288 -->
{"kind":"in","name":"supergit.trace.epoch","op":"supergit.trace","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141","type":"snapshot"}
<!-- end book:1002201e200100000000 -->
<!-- begin book:1002201e200200000000@f1c3a65d24bc3fc4ab8632f4fe4f1d44291f0d43f6f5c9a3f48e27b904a07fc6 -->
{"kind":"out","name":"supergit.trace.nodes","op":"supergit.trace","outside":["owner"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141","type":"the linked nodes"}
<!-- end book:1002201e200200000000 -->

## Links

<!-- begin book:10042001000000000000@e2992788278b18e1e0a9c1928634df5f7b79f9220253116380da6c26d7a1b0a8 -->
{"from":"book:10022001200300000000@ef2e78ad6b5ae74350089520a9bb030aa79a0f399f5e933e33b4e123fb463470","kind":"edge","name":"ada.checkpoint.decision to horus.dispatch.decision","recipient":"book:1002200c000000000000@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:1002200c200400000000@d62acdedc5eb786bdae33627e4a384fff7d9700d2f587f80abfc432a80323e28"}
<!-- end book:10042001000000000000 -->
<!-- begin book:10042002000000000000@1142171fe966a2290b89ca283a22a03b4e71153e06483573682f956436cf104b -->
{"from":"book:10022002200b00000000@8113a4c72b887f3b0072438c1c96050f7df53a1009f731029758c2da98e960d9","kind":"edge","name":"ariadne.audit.ruling to horus.audit_ruling.record","recipient":"book:1002200b000000000000@aa8e22a35032c797ae6df0de433c4f570923f501792958e673332f6b711d3c73","to":"book:1002200b200100000000@c326a9dda6eaac98d4ac01c2d73fa2b043d178084e5ed960a1b45b1c438b047d"}
<!-- end book:10042002000000000000 -->
<!-- begin book:10042003000000000000@df114bf73def641a12691c60dcf49697600993babfbb05960eec6202e9972ed9 -->
{"from":"book:10022002200b00000000@8113a4c72b887f3b0072438c1c96050f7df53a1009f731029758c2da98e960d9","kind":"edge","name":"ariadne.audit.ruling to reaper.inquire.ruling","recipient":"book:1002201a000000000000@232a8fba115719959a6c04f4f5b1cc9c4f86f56396023cee6453c503373fc12f","to":"book:1002201a200200000000@b31d900e0dceb825aceaf7575dc6efa2d8b9021de0f5178d163bee8637794f28"}
<!-- end book:10042003000000000000 -->
<!-- begin book:10042004000000000000@30cff7aa00dcd52b2faca9d027d7e1e2fefa4ab5f0c96c5266b40c77d6a42804 -->
{"from":"book:10022003200300000000@defc3d81f4a940d7c6232a2b813156b757d8735e854fa632176cbfe0d61f1ef7","kind":"edge","name":"canary.observe.matrix to ada.checkpoint.evidence","recipient":"book:10022001000000000000@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd","to":"book:10022001200200000000@3b69b3136674bfcd706b1d12f853e18b7c0fe76c2b02eadd34aeae297034ac8e"}
<!-- end book:10042004000000000000 -->
<!-- begin book:10042005000000000000@a4d6b6677fc8d2095088b45494c5c921b995b98e777498b0bf8cdb541b68855c -->
{"from":"book:10022003200300000000@defc3d81f4a940d7c6232a2b813156b757d8735e854fa632176cbfe0d61f1ef7","kind":"edge","name":"canary.observe.matrix to reaper.inquire.matrix","recipient":"book:1002201a000000000000@232a8fba115719959a6c04f4f5b1cc9c4f86f56396023cee6453c503373fc12f","to":"book:1002201a200100000000@91b223fab8ef17c45a36eb26f7cbcd26c0f5f6cf88bf6a833e7aead94df4af12"}
<!-- end book:10042005000000000000 -->
<!-- begin book:10042006000000000000@dce90f526b5f7c837ea80cebe6be15082240246540b58cdb0fc416a98a608a38 -->
{"from":"book:10022004200200000000@12b860b77f89ea868db7fb94de41ad80e6172a68467c5056a61c5369725ceec2","kind":"edge","name":"chiron.install.universe to horus.dispatch.universe","recipient":"book:1002200c000000000000@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:1002200c200200000000@4a3aefc1057d6141dfa5580fc44abae08a766e7d62de19f4ab976ecfea8ad719"}
<!-- end book:10042006000000000000 -->
<!-- begin book:10042007000000000000@19e01a775c10b0fbd7a414d50c7bf9bc49f630d85420f0c0949885c91a85db8b -->
{"from":"book:10022007200200000000@7a316a71a936c13345049361b98b5bd71a399fd3b6465dfdb1732879781b27eb","kind":"edge","name":"hecate.enumerate.case_list to megistus.testgen.case_list","recipient":"book:10022018000000000000@1030075674b41aa1735af5fddef400d2bb98a661701678340c9c36e4a1551a2b","to":"book:10022018200200000000@45eca84b02970624f5f563c5783ab9788d97bab483f365c0236cf51a1dbb1f65"}
<!-- end book:10042007000000000000 -->
<!-- begin book:10042008000000000000@c522bdf370f3d9203c14e19ac2a6df45dc13302427d776652d0c26288388ffe9 -->
{"from":"book:1002200b200200000000@f62b9f68d1c40659286bd23277ecf30b216fb5d99abdafcc1819a06802b0a43a","kind":"edge","name":"horus.audit_ruling.allowed to horus.heal.ruling","recipient":"book:1002200d000000000000@8201812ed7621205434acff7a616b0ed8045e7245b86dd8367c2c663e4126cdb","to":"book:1002200d200200000000@3ce06f82116d0d89746672d473471f2a4826dfcaffac287bc793753b7503dcae"}
<!-- end book:10042008000000000000 -->
<!-- begin book:10042009000000000000@2df9e5126d67a7abb69dc539fbad1f97ed71802031c96a2f648bce34de7b7645 -->
{"from":"book:1002200c200500000000@33ae8f7ece45efb1a57cbbedae0b52e4be0596cd509a65d5ecc7b2e9fde60e4b","kind":"edge","name":"horus.dispatch.frame to ada.checkpoint.instruction","recipient":"book:10022001000000000000@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd","to":"book:10022001200100000000@fba564f2815ce1f8300169969b680dcc9a3d5de97cc430e326893354a135d4c6"}
<!-- end book:10042009000000000000 -->
<!-- begin book:1004200a000000000000@2a03509e5233d1a94824e375bfbea3b3f2ae8eef95e6740ba5cb0beb703eb163 -->
{"from":"book:1002200c200500000000@33ae8f7ece45efb1a57cbbedae0b52e4be0596cd509a65d5ecc7b2e9fde60e4b","kind":"edge","name":"horus.dispatch.frame to canary.observe.placement","recipient":"book:10022003000000000000@3dce8f6ec17fe32ab6112187cf2accb479e88edf72e1ca50965bc86d9dbc5c8d","to":"book:10022003200100000000@913e74a17641743e783fcbdb2ec2c9568ba5614f89c1457f614083643d52b682"}
<!-- end book:1004200a000000000000 -->
<!-- begin book:1004200b000000000000@cdc400aaf7648e634beb376e7ded8c5d96564a69734892db9eb00ab5b9127e39 -->
{"from":"book:1002200d200300000000@9e75e48a338e7f2227402802fe877e2c54a070d5b26e4fae66a5cb6715adfa8f","kind":"edge","name":"horus.heal.revision to horus.dispatch.rail","recipient":"book:1002200c000000000000@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:1002200c200100000000@4bfbaf5b22a2a3bc9e44bda6f8c0c89f93512cc9c0f1c2f33c19081e802ef405"}
<!-- end book:1004200b000000000000 -->
<!-- begin book:1004200c000000000000@3df4931c46a0890115870206279fa609cba37696d6b93414ea4400679bcf9f34 -->
{"from":"book:1002200e200600000000@c647368b0efbfcbb9db8643a53f006d03679e4c5861cfb89b1c68c1346b76949","kind":"edge","name":"horus.run_suite.canaries to ariadne.audit.canaries","recipient":"book:10022002000000000000@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0","to":"book:10022002200300000000@24a70ca959ae2df9a4535c2f3721db5e36d147aef6c2957b5552f7a0ceefaf0c"}
<!-- end book:1004200c000000000000 -->
<!-- begin book:1004200d000000000000@8a589f18a6f9c437c3202c5720a15056410dd710bc6f03c416a73fb559d636ab -->
{"from":"book:1002200e200500000000@499e296bff1d672d74174c17c1871f0f8cef9760df78c7cd137da6d68f615ecf","kind":"edge","name":"horus.run_suite.red to horus.spot_heal.red","recipient":"book:1002200f000000000000@bc9020dd6295b790ef97ca567fdca63f81ca41dc3a4ab55a2a313347c5c96c0a","to":"book:1002200f200100000000@b661e82df56f2c0df0e48b5a24ae005b7cb9584aea42473c93e929bf4520b534"}
<!-- end book:1004200d000000000000 -->
<!-- begin book:1004200e000000000000@ef20f0b7248c0249d53408769d1e354ec7732998795c1ec91c6393fc2b06c010 -->
{"from":"book:1002200e200400000000@4ce045525f681bc874f35b029ebb6657bf8263d6a86af1c55337af232712ce92","kind":"edge","name":"horus.run_suite.report to ariadne.audit.report","recipient":"book:10022002000000000000@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0","to":"book:10022002200200000000@895cad8d03e07bd6e180c4480ff46b2ef47d8e4e3639c23d9160a01d457658b4"}
<!-- end book:1004200e000000000000 -->
<!-- begin book:1004200f000000000000@89bb1632beb7f00eccdfc09c7209fda5bc2b270962a5fb5af6fbc63681c3dbe7 -->
{"from":"book:1002200f200300000000@1e934d85ad80879ce3d37a62e7e3a089f04b612e7777dbe9554d10ec4846e7e4","kind":"edge","name":"horus.spot_heal.patched to horus.run_suite.source","recipient":"book:1002200e000000000000@6d6ae73aa6ae6067240ef2479f77fef07e491574ef3429970521061feddf7ac7","to":"book:1002200e200200000000@f47125a7b4857d0d0380e4f93098abbf40e6f2854848ab6ac77f2924a8221a6f"}
<!-- end book:1004200f000000000000 -->
<!-- begin book:10042010000000000000@b876fa38c4e66eff64016364d8337bc9171f7f548b4220711fb39b04457276ad -->
{"from":"book:1002200f200200000000@fdbf7e8f8628b9d1c51884b9c5842b90d3628cdbeeb733b9ca7a378d784a7cf1","kind":"edge","name":"horus.spot_heal.status to ariadne.audit.report","recipient":"book:10022002000000000000@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0","to":"book:10022002200200000000@895cad8d03e07bd6e180c4480ff46b2ef47d8e4e3639c23d9160a01d457658b4"}
<!-- end book:10042010000000000000 -->
<!-- begin book:10042011000000000000@8fa55c0385ea5292d4f3d0c7b61c2ecde8a4eeb0f5914d15feb871bff7e66653 -->
{"from":"book:10022010200200000000@6d4081f824afea2e0ae4c5cd07474b00f6683b01b28bdadf3f78c893cdc06c3d","kind":"edge","name":"jacquard.rubric.rows to ada.checkpoint.evidence","recipient":"book:10022001000000000000@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd","to":"book:10022001200200000000@3b69b3136674bfcd706b1d12f853e18b7c0fe76c2b02eadd34aeae297034ac8e"}
<!-- end book:10042011000000000000 -->
<!-- begin book:10042012000000000000@5ed59ac4d6903880182eb2d888a989b1ef38283fe5b12f64ffcfd1b0594adb31 -->
{"from":"book:10022010200200000000@6d4081f824afea2e0ae4c5cd07474b00f6683b01b28bdadf3f78c893cdc06c3d","kind":"edge","name":"jacquard.rubric.rows to megistus.judge.claim","recipient":"book:10022015000000000000@7a55978cfd0cc9f69577dbe42cfc94e8549d786bd2ca19dbfcdd9933808f792c","to":"book:10022015200100000000@0ade26d2d45452c271c92fad1b2ce207424c0cce887c7f4c732f01a6432b76c3"}
<!-- end book:10042012000000000000 -->
<!-- begin book:10042013000000000000@aef6af33c0d42b28fe1c53aab93ad730c61d9a5758316c64620207cd5e4a9907 -->
{"from":"book:10022012200300000000@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to ariadne.audit.spec","recipient":"book:10022002000000000000@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0","to":"book:10022002200400000000@09661cb323bfd6f04f2a9009a56c03d4ae64f8e84ee06bdbd6292729d39ceeaa"}
<!-- end book:10042013000000000000 -->
<!-- begin book:10042014000000000000@225a4ddd83766a11fd736b83b6771901948e601f61f89e7659b6b2e50b152a41 -->
{"from":"book:10022012200300000000@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to hecate.enumerate.slice","recipient":"book:10022007000000000000@ac2689845cf7d09b613731946a15731f37e7fcf9baf624bf34792be71b603a16","to":"book:10022007200100000000@6ed9e2368412b1c92973520691d07c2f3ba956a79eb773c5c5b7d88f667e6ca2"}
<!-- end book:10042014000000000000 -->
<!-- begin book:10042015000000000000@706bd68aa5829ffd14d45c8d019cb029db0f46d372c2fd5554ace17e85c77fc8 -->
{"from":"book:10022012200300000000@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to horus.dispatch.packets","recipient":"book:1002200c000000000000@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:1002200c200300000000@d258053645935a17711d520e76efbbf9f40515782c8ca91114aab647a8f71dce"}
<!-- end book:10042015000000000000 -->
<!-- begin book:10042016000000000000@206f05e7e3ce41808ffe1d00886b23c6f722f2da0fdf5735b3fd895b8e867de3 -->
{"from":"book:10022012200300000000@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to megistus.lower.slice","recipient":"book:10022016000000000000@7724f1fc266bccc9578fa958e81f0ab6e6f4a65db9ae56bd66f98af075ff4af4","to":"book:10022016200100000000@1be98eb93ea83f0a5c8accdfad5699c8f670a1807bc2ff18f753a647a4bd0359"}
<!-- end book:10042016000000000000 -->
<!-- begin book:10042017000000000000@c16a979d4264c240dcbcee97991566ccf3799fa1216c0273affd9e5d00094599 -->
{"from":"book:10022012200300000000@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to megistus.testgen.slice","recipient":"book:10022018000000000000@1030075674b41aa1735af5fddef400d2bb98a661701678340c9c36e4a1551a2b","to":"book:10022018200100000000@de3dd3e7e112628afbd2e79fcb5dcd71a4ebb53c988e9014cc1b8f420003bd2a"}
<!-- end book:10042017000000000000 -->
<!-- begin book:10042018000000000000@ea52d7f86f92e1fd9854696319caa0a11e4e72fb1b6a7245db11437bd0d78582 -->
{"from":"book:10022013200300000000@ad1a104afd7a41f8289959694e851a406401fea4f569c7bad1a02404d2957cdb","kind":"edge","name":"legis.compile.rail to horus.dispatch.rail","recipient":"book:1002200c000000000000@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:1002200c200100000000@4bfbaf5b22a2a3bc9e44bda6f8c0c89f93512cc9c0f1c2f33c19081e802ef405"}
<!-- end book:10042018000000000000 -->
<!-- begin book:10042019000000000000@562bbb5840f09795c424f4da92305bd3055e9ceecce8a409d5b7514f5d69600a -->
{"from":"book:10022014200200000000@0b20c5693a9d0dcd974897dc52aee6cdffed2fc104871b835ef9eebf8eb6fed8","kind":"edge","name":"megistus.down.correction to megistus.up.claim","recipient":"book:10022019000000000000@622e0401372b6d572228c990b26f0bfcae895c4a13c1976cd4394f2b8c3fa5eb","to":"book:10022019200100000000@94b35c95a14edcea19395ec6b7fc45f2724144c86117fe69afbdac97440297ce"}
<!-- end book:10042019000000000000 -->
<!-- begin book:1004201a000000000000@9df3e3d52cfd0e49701f5cd081e5cc01c4c9a4e86707d6a4073e8be37cf9224d -->
{"from":"book:10022015200800000000@628c0773880571a2a2ae153fecce7d668b5eb7765383a4f78c56f70a21de7418","kind":"edge","name":"megistus.judge.notes to megistus.repair.failure","recipient":"book:10022017000000000000@5b02adc8df7e8a11d83bff2b1c495f9fe49c38d47c54c7f7ab35d146102432e1","to":"book:10022017200100000000@69d2d8f4ff7b11d6e70a17302817c7b6648b16198bd9626e8cc47a929c641e54"}
<!-- end book:1004201a000000000000 -->
<!-- begin book:1004201b000000000000@7229e1015930ee4764a7d07df41f2ade521760e1df8816779ac51e83f763d18b -->
{"from":"book:10022016200300000000@cd39bc26db990294a46ca2b63a9d93e10c4a42769d2e7d27e9bc6a280edef3f0","kind":"edge","name":"megistus.lower.code to horus.run_suite.source","recipient":"book:1002200e000000000000@6d6ae73aa6ae6067240ef2479f77fef07e491574ef3429970521061feddf7ac7","to":"book:1002200e200200000000@f47125a7b4857d0d0380e4f93098abbf40e6f2854848ab6ac77f2924a8221a6f"}
<!-- end book:1004201b000000000000 -->
<!-- begin book:1004201c000000000000@d511306f7ac38ed37921fa563a67770f97ff7010ca0746133195cc021cdfcf1b -->
{"from":"book:10022016200300000000@cd39bc26db990294a46ca2b63a9d93e10c4a42769d2e7d27e9bc6a280edef3f0","kind":"edge","name":"megistus.lower.code to megistus.judge.claim","recipient":"book:10022015000000000000@7a55978cfd0cc9f69577dbe42cfc94e8549d786bd2ca19dbfcdd9933808f792c","to":"book:10022015200100000000@0ade26d2d45452c271c92fad1b2ce207424c0cce887c7f4c732f01a6432b76c3"}
<!-- end book:1004201c000000000000 -->
<!-- begin book:1004201d000000000000@526764f17a849b621f8ca3ebe9a1727b53f379f24a5d9068cea3e6bff2b1bb19 -->
{"from":"book:10022016200300000000@cd39bc26db990294a46ca2b63a9d93e10c4a42769d2e7d27e9bc6a280edef3f0","kind":"edge","name":"megistus.lower.code to megistus.up.claim","recipient":"book:10022019000000000000@622e0401372b6d572228c990b26f0bfcae895c4a13c1976cd4394f2b8c3fa5eb","to":"book:10022019200100000000@94b35c95a14edcea19395ec6b7fc45f2724144c86117fe69afbdac97440297ce"}
<!-- end book:1004201d000000000000 -->
<!-- begin book:1004201e000000000000@dd40d59fca095a4c472ea666f89ef66a98cf219a78e98bec9a3e352330027357 -->
{"from":"book:10022017200200000000@1a571ba85121bf30adf66d07694932273940db6cc2d57258e4ba4a0d87651a96","kind":"edge","name":"megistus.repair.changed to megistus.judge.claim","recipient":"book:10022015000000000000@7a55978cfd0cc9f69577dbe42cfc94e8549d786bd2ca19dbfcdd9933808f792c","to":"book:10022015200100000000@0ade26d2d45452c271c92fad1b2ce207424c0cce887c7f4c732f01a6432b76c3"}
<!-- end book:1004201e000000000000 -->
<!-- begin book:1004201f000000000000@b83bec6bf6680a182f837274eee3a8c6dfada57f84096adf809a14ac40a3a073 -->
{"from":"book:10022018200300000000@12cfa7ab56e44cf53c9edc5c480be04d52b004d1cf3fe5b6e22d99428a1c58a1","kind":"edge","name":"megistus.testgen.tests to horus.run_suite.tests","recipient":"book:1002200e000000000000@6d6ae73aa6ae6067240ef2479f77fef07e491574ef3429970521061feddf7ac7","to":"book:1002200e200100000000@d1b7a62ea560c0feaa38d164ddea822c908927f6044468d6e8443bf59371dcaa"}
<!-- end book:1004201f000000000000 -->
<!-- begin book:10042020000000000000@ae317a85d69f0ddbcc7f7a57262b2165f41cd3b02f6ec545dce311891a6ce4d7 -->
{"from":"book:10022018200300000000@12cfa7ab56e44cf53c9edc5c480be04d52b004d1cf3fe5b6e22d99428a1c58a1","kind":"edge","name":"megistus.testgen.tests to megistus.lower.tests","recipient":"book:10022016000000000000@7724f1fc266bccc9578fa958e81f0ab6e6f4a65db9ae56bd66f98af075ff4af4","to":"book:10022016200200000000@18a53261477b4985bd0e995a82d05add49dd7e6776c5c55274cb7242b77241a8"}
<!-- end book:10042020000000000000 -->
<!-- begin book:10042021000000000000@0691b043592161f1307ab1e3db60fb7e19ca623b276a88fd20b85816aeeb0adb -->
{"from":"book:10022019200200000000@f1e17fb1708a0d564eb3ecd1944635b09ee7efb4ca9c34ee7bbb185262dd1031","kind":"edge","name":"megistus.up.counterexample to megistus.down.counterexample","recipient":"book:10022014000000000000@8af97e9ff6ec111681fe4b585dca15a989d77cd26a1a4aa23db57817716f3b07","to":"book:10022014200100000000@8de9e845f7c7f96bc8f996a1b0968b3fa04fe44e8b4e0c5d5f396949e4e368a4"}
<!-- end book:10042021000000000000 -->
<!-- begin book:10042022000000000000@82a3b036d168ad1e5d1c578778809422edf51a3bb6670281b4b598023c1d92ca -->
{"from":"book:1002201a200300000000@8924a1aba43e2fe4a319f5ef915c339ca1c85ca31a74ada7e3d9d21e44ffb7a2","kind":"edge","name":"reaper.inquire.finding to ada.checkpoint.evidence","recipient":"book:10022001000000000000@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd","to":"book:10022001200200000000@3b69b3136674bfcd706b1d12f853e18b7c0fe76c2b02eadd34aeae297034ac8e"}
<!-- end book:10042022000000000000 -->
<!-- begin book:10042023000000000000@5378562c577b9d5eab1eb9fb55df6169d1f226e5eb3f38e7f50ded4fc27a659d -->
{"from":"book:1002201a200300000000@8924a1aba43e2fe4a319f5ef915c339ca1c85ca31a74ada7e3d9d21e44ffb7a2","kind":"edge","name":"reaper.inquire.finding to horus.heal.finding","recipient":"book:1002200d000000000000@8201812ed7621205434acff7a616b0ed8045e7245b86dd8367c2c663e4126cdb","to":"book:1002200d200100000000@a4f2252c00dd45904cc3277a7ca4a93b559fbba99b6815d7beddeb6b7bf3e077"}
<!-- end book:10042023000000000000 -->
<!-- begin book:10042024000000000000@b3f4ba19f5985d76ad1011b8f4f256e9e04027300f0b382363420e47d5bb13a2 -->
{"from":"book:1002201d200200000000@4a19c5b03e79e5d27c9d5739de38af45188f9cfbcde9c112468ea84fcd590cce","kind":"edge","name":"supergit.scan.epoch to supergit.trace.epoch","recipient":"book:1002201e000000000000@36013fcd9e019897a3f9a8c44ab6a53d8c57becc531c10c7de6a59d858f175dc","to":"book:1002201e200100000000@4ae4ca4d63f6cfca10f742addd7b9d9ebc0a5c395ce7ddb7c425e8f717634288"}
<!-- end book:10042024000000000000 -->

## Positions

<!-- begin book:10032001000000000000@58c99e28d03ee368b00ac9ca1bf9688cc9a75af02aaa872e5c8c8d323a3934f5 -->
{"kind":"position","name":"chiron.install","output":"universe","recipient":"chiron-constellation","runs":"chiron.install","src":"legis@4b6ac84:skills/legis/references/Legis.json:5"}
<!-- end book:10032001000000000000 -->
<!-- begin book:10032002000000000000@425de3f68e61e637b094c2693f73023614eff52025cdb766ba0ce3c616a665cb -->
{"kind":"position","name":"horus.admit","output":"commission","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:9"}
<!-- end book:10032002000000000000 -->
<!-- begin book:10032003000000000000@212932eeac7ee14c3945ff5501008ad90fcafa32371373f7fb14f593dd0d6727 -->
{"kind":"position","name":"horus.epochs","output":"epoch","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:13"}
<!-- end book:10032003000000000000 -->
<!-- begin book:10032004000000000000@714df13d9dcae364f6aa08a1551d9b31f48cd0dc05f5975566b92576bb4a4629 -->
{"kind":"position","name":"hecate.enumerate","output":"case_list","recipient":"triple-hecate","runs":"hecate.enumerate","src":"legis@4b6ac84:skills/legis/references/Legis.json:17"}
<!-- end book:10032004000000000000 -->
<!-- begin book:10032005000000000000@b6f1ceb1296faf7fd6bd69f46a09c24d64d5f70036c4e602317223594904c5f6 -->
{"kind":"position","name":"megistus.testgen","output":"test_candidate","recipient":"trismegistus","runs":"megistus.testgen","src":"legis@4b6ac84:skills/legis/references/Legis.json:21"}
<!-- end book:10032005000000000000 -->
<!-- begin book:10032006000000000000@d10fa27fc52aaac3a03ee54bd87c794527443e24d299389f38a0456d2a9aebeb -->
{"kind":"position","name":"megistus.plan","output":"qualified_plan","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:29"}
<!-- end book:10032006000000000000 -->
<!-- begin book:10032007000000000000@d280541564230481058152754118d6d1c5c136f8b6f1244b2f41a341efc40f8e -->
{"kind":"position","name":"megistus.code","output":"candidate_code","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:33"}
<!-- end book:10032007000000000000 -->
<!-- begin book:10032008000000000000@9e934a6cb898a0e9daf0472e327633149842787bc6e0f206674da163c7e0b7f1 -->
{"kind":"position","name":"horus.run_suite","output":"suite_run","recipient":"bound runner","runs":"horus.run_suite","script":"run_suite.py","src":"legis@4b6ac84:skills/legis/references/Legis.json:37"}
<!-- end book:10032008000000000000 -->
<!-- begin book:10032009000000000000@92daa73ea065b1a0497374b35308f6d7829cb6f49207454dfaa90772b7433746 -->
{"kind":"position","name":"horus.epoch_join","output":"epoch_candidate","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:42"}
<!-- end book:10032009000000000000 -->
<!-- begin book:1003200a000000000000@5ed7a75910653cdac8816ce7d1f2ccb99444b3ea07f9cb3cf9aa998d44353df9 -->
{"kind":"position","name":"horus.epoch_qualify","output":"epoch_delivery","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:46"}
<!-- end book:1003200a000000000000 -->
<!-- begin book:1003200b000000000000@e20426dc692b9202c86478793053c3783a54d03d9d962a21c5395e807a2e1598 -->
{"kind":"position","name":"canary.expected","output":"placement_roster","recipient":"canary","src":"legis@4b6ac84:skills/legis/references/Legis.json:50"}
<!-- end book:1003200b000000000000 -->
<!-- begin book:1003200c000000000000@d84f0eb563e22d98565994ce832b34e07b0667ae65fc09fcba46a012fdbeada0 -->
{"kind":"position","name":"canary.actual","output":"read_receipt","recipient":"canary","runs":"canary.observe","src":"legis@4b6ac84:skills/legis/references/Legis.json:54"}
<!-- end book:1003200c000000000000 -->
<!-- begin book:1003200d000000000000@dd866b540dfcd7a118224a4554e18fb0240f2d4c53fc670a8fed90b378b054e7 -->
{"kind":"position","name":"canary.settle","output":"matrix","recipient":"canary","src":"legis@4b6ac84:skills/legis/references/Legis.json:58"}
<!-- end book:1003200d000000000000 -->
<!-- begin book:1003200e000000000000@fe79c1ff62f332c326faccd4cdb0e0a818e04582077290a9fda8c1aadd495ccd -->
{"kind":"position","name":"ada.checkpoint","output":"continuation_decision","recipient":"lovelace","runs":"ada.checkpoint","src":"legis@4b6ac84:skills/legis/references/Legis.json:62"}
<!-- end book:1003200e000000000000 -->
<!-- begin book:1003200f000000000000@b58371e3f6022e1e3efe720845d7021c640691d8262197587e5221a3f96f7352 -->
{"kind":"position","name":"janus.compare","output":"rival_ruling","recipient":"janus","runs":"janus.compare","src":"legis@4b6ac84:skills/legis/references/Legis.json:66"}
<!-- end book:1003200f000000000000 -->
<!-- begin book:10032010000000000000@e09ce425c014da33adb296b4e5e244f7c3d75568a5318937401cbe4fe0f68113 -->
{"kind":"position","name":"reaper.inquire","output":"finding","recipient":"reaper","runs":"reaper.inquire","src":"legis@4b6ac84:skills/legis/references/Legis.json:70"}
<!-- end book:10032010000000000000 -->
<!-- begin book:10032011000000000000@b34d84807bf8aa71940fb4b8775350c63a8e35d83f98bc9f7b3af375df858567 -->
{"kind":"position","name":"horus.flash","output":"changed_premise","recipient":"horus","runs":"horus.heal","script":"spot_heal.py","src":"legis@4b6ac84:skills/legis/references/Legis.json:74"}
<!-- end book:10032011000000000000 -->
<!-- begin book:10032012000000000000@1c10f56af92d29d3643015d9544823b593c3cac37cd33085efad9aea04f10f74 -->
{"kind":"position","name":"horus.reopen","output":"resume_frame","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:79"}
<!-- end book:10032012000000000000 -->
<!-- begin book:10032013000000000000@9d6af56380df5f15120a8ac5ab662f261d02460bed07dac2a85249971afa56ff -->
{"kind":"position","name":"horus.defer","output":"saved_continuation","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:83"}
<!-- end book:10032013000000000000 -->
<!-- begin book:10032014000000000000@fe330c2e1a4e56253a32c92a9ccea48f3d5801eec8dadd31564d72dc27b47c1b -->
{"kind":"position","name":"horus.resume","output":"resume_frame","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:87"}
<!-- end book:10032014000000000000 -->
<!-- begin book:10032015000000000000@e1aed7875edd952dd3d1c4acf0fa72ada55057127c06ed47d336e2bf402d8698 -->
{"kind":"position","name":"horus.root_join","output":"root_qualified","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:91"}
<!-- end book:10032015000000000000 -->
<!-- begin book:10032016000000000000@c53687ad202e67b9ba2793c91f944b466d439d1c49ada69650bf5e291cb19c65 -->
{"kind":"position","name":"horus.reduce","output":"release_snapshot","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:95"}
<!-- end book:10032016000000000000 -->
<!-- begin book:10032017000000000000@841dcfc3692140cc282c7f10eb5b1363abd06bc1da7141e6e3fa994d505bd45a -->
{"kind":"position","name":"horus.deliver","output":"artifact","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:99"}
<!-- end book:10032017000000000000 -->
<!-- begin book:10032018000000000000@b61853f8c5757c04609b2312043ff95915c52d2a6dbf190fa2068b398bb1b4bf -->
{"kind":"position","name":"horus.reproduce","output":"descendant_artifact","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:103"}
<!-- end book:10032018000000000000 -->
<!-- begin book:10032019000000000000@244fe80685cbe46abede511488246201d980eacbbe8621db262f0c182979e409 -->
{"kind":"position","name":"horus.settle","output":"settled_cut","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:107"}
<!-- end book:10032019000000000000 -->
<!-- begin book:1003201a000000000000@9c994576b39b133230ab884cd125370d190b8646b9373f1d78894effdf905692 -->
{"kind":"position","name":"horus.partial","output":"artifact","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:111"}
<!-- end book:1003201a000000000000 -->
<!-- begin book:1003201b000000000000@49a7e4e9addd2f616a2efd3322f7f2a0a96c6d8195b29ecdc9c7f6cd338b6dcb -->
{"kind":"position","name":"horus.port_contract","output":"expected_ports","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:115"}
<!-- end book:1003201b000000000000 -->
<!-- begin book:1003201c000000000000@e101960260cb0bd6ede5cc8dd45be548d73c92d97b0eeed2ceffc2424405ba27 -->
{"kind":"position","name":"megistus.root_integration_testgen","output":"integration_tests","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:119"}
<!-- end book:1003201c000000000000 -->
<!-- begin book:1003201d000000000000@26a62baac5ea8e51847cad3a5903a620b04431a6bda552f47c04f521af87b0ba -->
{"kind":"position","name":"horus.swarm_dispatch","output":"epoch_dispatch","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:123"}
<!-- end book:1003201d000000000000 -->
<!-- begin book:1003201e000000000000@6c8d3ad52398639c0a7bcfcb3cc61f9689a6dbf5e9a6bdeab154254e66bb3288 -->
{"kind":"position","name":"horus.swarm_collect","output":"swarm_deliveries","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:127"}
<!-- end book:1003201e000000000000 -->
<!-- begin book:1003201f000000000000@2cb6a07839d7330cf568d7e50dbb9ed2c436434fe7a4e7473cd94902af5c8cb4 -->
{"kind":"position","name":"horus.wire","output":"wired_candidate","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:131"}
<!-- end book:1003201f000000000000 -->
<!-- begin book:10032020000000000000@29a9a86edaaab87954af52b7217d03b0d55852fb19a82d357015e05bc71379b2 -->
{"kind":"position","name":"megistus.wire_gate","output":"qualified_wiring","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:135"}
<!-- end book:10032020000000000000 -->
<!-- begin book:10032021000000000000@ae78c865d77abfe0c710f9c2b80c6e7880b4f0fa993a346eeadd946ac942d5b4 -->
{"kind":"position","name":"horus.intervene","output":"recovery_effect","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:139"}
<!-- end book:10032021000000000000 -->
<!-- begin book:10032022000000000000@1b99eed28ce23bb1c3d04c3fcae92fe1b60a1a222825642ae6df4f023c022f00 -->
{"kind":"position","name":"examiner.independent","output":"examiner_report","recipient":"independent examiner","src":"legis@4b6ac84:skills/legis/references/Legis.json:143"}
<!-- end book:10032022000000000000 -->
<!-- begin book:10032023000000000000@75d7c0841fd3f8c65aef50669ec231f44a92867d892e9fddb0e4e9e73cd759b1 -->
{"kind":"position","name":"megistus.up","output":"counterexample_or_support","recipient":"trismegistus","runs":"megistus.up","src":"legis@4b6ac84:skills/legis/references/Legis.json:147"}
<!-- end book:10032023000000000000 -->
<!-- begin book:10032024000000000000@f752ded31fdd74cf1917c3754a33fe23417634cf45f891a5e8cafee39fe2bd91 -->
{"kind":"position","name":"megistus.down","output":"correction_or_confirmation","recipient":"trismegistus","runs":"megistus.down","src":"legis@4b6ac84:skills/legis/references/Legis.json:151"}
<!-- end book:10032024000000000000 -->
<!-- begin book:10032025000000000000@69124a52231e78b5cc223ab5f18c002d7e04e8edca86a638fc9604f5a7a8d913 -->
{"kind":"position","name":"megistus.gates","output":"six_current_passes","recipient":"trismegistus","runs":"megistus.judge","src":"legis@4b6ac84:skills/legis/references/Legis.json:155"}
<!-- end book:10032025000000000000 -->
<!-- begin book:10032026000000000000@7133bcd890b99859a718ef3ea72e01871adece17d0236ea2f8c1b574a70a6961 -->
{"kind":"position","name":"megistus.lower_plan","output":"plan_candidate","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:159"}
<!-- end book:10032026000000000000 -->
<!-- begin book:10032027000000000000@fa0e809294f9aceddcc3392071fdc9180f753b3c4d6014e194e6d8890ade94ee -->
{"kind":"position","name":"megistus.lower_code","output":"implementation_candidate","recipient":"trismegistus","runs":"megistus.lower","src":"legis@4b6ac84:skills/legis/references/Legis.json:163"}
<!-- end book:10032027000000000000 -->
<!-- begin book:10032028000000000000@a2bd622c8adeb9783242655c706325b6e98451d7fcf550eeddb57562b09b59b9 -->
{"kind":"position","name":"megistus.trace_wire","output":"wire_trace","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:167"}
<!-- end book:10032028000000000000 -->
<!-- begin book:10032029000000000000@271b3097b53737a2e86cf616e9769b848f54afab2b22fe5c3f6fbf089a391bb7 -->
{"kind":"position","name":"megistus.root","output":"root_claim","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:171"}
<!-- end book:10032029000000000000 -->
<!-- begin book:1003202a000000000000@48caf50ec54001ed27285e018ee569fe81fcc8919b4d04962ff78c593474fc21 -->
{"kind":"position","name":"megistus.repair_premise","output":"bounded_repair","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:175"}
<!-- end book:1003202a000000000000 -->
<!-- begin book:1003202b000000000000@99ce1f34303636ec0800722b264340f3f26834545e2393300bff9b85ceacf97a -->
{"kind":"position","name":"megistus.reader","output":"reader_claim","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:179"}
<!-- end book:1003202b000000000000 -->
<!-- begin book:1003202c000000000000@fe34d8d944f3a80dd9db95d71cf1d8c5140d9e056eedec150c9a2ea3a065bc4b -->
{"kind":"position","name":"megistus.join","output":"join_claim","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:183"}
<!-- end book:1003202c000000000000 -->
<!-- begin book:1003202d000000000000@1c8dacbcf9675caaa5cbf322d64f28b25ad43367f1a80fa1f3394143549c9d4d -->
{"kind":"position","name":"reader.execute","output":"actual_effect","recipient":"bound reader","src":"legis@4b6ac84:skills/legis/references/Legis.json:187"}
<!-- end book:1003202d000000000000 -->
<!-- begin book:1003202e000000000000@9b4a0bda3679994a97b8d98fa6a799a1aae926a696216390f828af90f0b926a7 -->
{"kind":"position","name":"ada.rejoin","output":"saved_return","recipient":"lovelace","src":"legis@4b6ac84:skills/legis/references/Legis.json:191"}
<!-- end book:1003202e000000000000 -->
