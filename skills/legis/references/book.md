# Book of operators

<!-- namespace book -->

Cut one entry with `book.py cut`, check them all with `book.py check`.

## Grammar

<!-- begin book:795f81fd2bde5a1cae77@3a6d9142c142a5620d8884e04d60c3bf2aff3784edfd60fb9edf91a104488e64 -->
{"form":"triple hecate","kind":"rule","means":"hecate.expand, all three tiers, unless reduce is asked for.","name":"hecate-default","op":"hecate.expand","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9"}
<!-- end book:795f81fd2bde5a1cae77 -->
<!-- begin book:257dda69abece4956a93@d3d81453706ecf175f0e6b79cce50ae5dea2d7edcaa406ff629687dc9ef9afb7 -->
{"form":"triple hecate ... reduce","kind":"rule","means":"hecate.reduce as well; only with explicit authorization.","name":"hecate-reduce","op":"hecate.reduce","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9"}
<!-- end book:257dda69abece4956a93 -->
<!-- begin book:c2963bb4abc8a7e7ed49@0a738649b56b93d8eb948d1bac84647fff06af0c4d5041c60730b626122710d8 -->
{"form":"triple hecate inside a build","kind":"rule","means":"hecate.enumerate only.","name":"hecate-build","op":"hecate.enumerate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:15"}
<!-- end book:c2963bb4abc8a7e7ed49 -->
<!-- begin book:6ccf878acbafe4f2ae40@e3abe8838143ef21f0f07118ef0c8f580107aca53c4eae8c8f52d63d22225d2e -->
{"form":"namespace:20hex@64hex","kind":"rule","means":"key@revision: the key names the item, the revision pins its content.","name":"reference","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:23"}
<!-- end book:6ccf878acbafe4f2ae40 -->
<!-- begin book:dc5393ad4de35eb5dbc2@910b7894cff50d2a8415ada524905d60ce073dfedd7ae41e6baa125291ff0ffa -->
{"form":"@loop-name","kind":"rule","means":"A named run of operators in Legis.json that the compiler expands.","name":"rail-loop","src":"legis@4b6ac84:skills/legis/references/Legis.json:338"}
<!-- end book:dc5393ad4de35eb5dbc2 -->
<!-- begin book:80cf1700ffd95dee91d5@7ba03a22aa4514e0254e55e2355ebf908fcc996bdea226ad25cc93b61c188bbf -->
{"kind":"rule","means":"The upward way: return evidence or the earliest counterexample to the responsible premise.","name":"megistus ^","op":"megistus.up","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","subject":"megistus","token":"^"}
<!-- end book:80cf1700ffd95dee91d5 -->
<!-- begin book:c4f4e2a193de64121bf3@b5cb4da3f5f34b6cc43d1d59c4355f5375ddbdd6d79701abe677b80b36ebf725 -->
{"kind":"rule","means":"The downward way: send the bounded assignment or correction down.","name":"megistus v","op":"megistus.down","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","subject":"megistus","token":"v"}
<!-- end book:c4f4e2a193de64121bf3 -->
<!-- begin book:07ff3f6eb7aa85bd5c29@e3fda6c07f2863582053248aadb868256bfc96bebb88b56577bbe7c3ee8b7712 -->
{"kind":"rule","means":"The upward way. Its match to reduce is UNCONFIRMED: the source says bidirectional enumeration and reduction and does not say which is up.","name":"triple hecate ^","op":"hecate.up","src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","subject":"triple hecate","token":"^"}
<!-- end book:07ff3f6eb7aa85bd5c29 -->
<!-- begin book:74392f1f19d2ff413680@7ac91ec3c947361a20625ee2baeabc7b50a94693c1eb9510d66a6abb960e19a8 -->
{"kind":"rule","means":"The downward way. Its match to expand is UNCONFIRMED, for the same reason.","name":"triple hecate v","op":"hecate.down","src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","subject":"triple hecate","token":"v"}
<!-- end book:74392f1f19d2ff413680 -->
<!-- begin book:e0659d2657c286542f0f@93a0518978b3c6b991d88421cc60b18c583bdce21b50383b1857d536d1acb537 -->
{"kind":"rule","means":"Expansion. Also what the bare name means.","name":"triple hecate expand","op":"hecate.expand","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9","subject":"triple hecate","token":"expand"}
<!-- end book:e0659d2657c286542f0f -->
<!-- begin book:c9363ed5e56fed573683@56f1b00a11860c26ed546fb2e5d100ac1cbea621b1e10b0737cee17443cba050 -->
{"kind":"rule","means":"Reduction. Writing it is the explicit authorization it needs.","name":"triple hecate reduce","op":"hecate.reduce","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9","subject":"triple hecate","token":"reduce"}
<!-- end book:c9363ed5e56fed573683 -->
<!-- begin book:562083a777794b0acf96@92a689f641fdb595ed36d9ed780cb6809e57dccf2433f8febd92e80204f39932 -->
{"kind":"rule","means":"UNDEFINED: no Patron source defines this word.","name":"triple hecate investigate","op":null,"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9","subject":"triple hecate","token":"investigate"}
<!-- end book:562083a777794b0acf96 -->
<!-- begin book:865cbe01d7733432e965@98fabb180dbb5525ed02c46c65a9f2c912e4e7691b0547283a8e0bcd58eaff84 -->
{"kind":"rule","max_rounds":4,"max_rounds_from":"our default, used when none is written","means":"Converge: repeat the steps written before it until one full round changes nothing.","name":"converge","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:175","subject":"*","token":"><","values":["converged","not converged: list what kept moving"]}
<!-- end book:865cbe01d7733432e965 -->
<!-- begin book:c4f4e2a193de64121bf3@fdd7a9c191e4ab876ee200ae7a027f06cc450c00dc2e4fc6be3ab53a5bdc7fef -->
{"form":"megistus ^v><","kind":"rule","max_rounds":4,"max_rounds_from":"our default, used when none is written","name":"megistus ^v><","repeat":"run the steps in order, again and again. Stop as converged after a full round that changes nothing. Stop as not converged when max_rounds rounds have run and the last one still changed something","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","steps":["megistus.up","megistus.down"],"subject":"megistus","then":"converge","values":["converged","not converged: list what kept moving"]}
<!-- end book:c4f4e2a193de64121bf3 -->
<!-- begin book:4c1576065025f5e2e7a6@2edbc78a869559067e33ffa15c95e8c43b537141073a6ae97e94ae455077a4d3 -->
{"form":"@test","kind":"rule","means":"megistus.testgen megistus.up megistus.down megistus.test_gate","name":"loop-test","src":"legis@4b6ac84:skills/legis/references/Legis.json:339"}
<!-- end book:4c1576065025f5e2e7a6 -->
<!-- begin book:5485f6ea07b3dbba2714@2f87bb16dca487e65722f786ab419e3aa54f220fb37765259a2a93fb8e579eb2 -->
{"form":"@integration","kind":"rule","means":"megistus.root_integration_testgen megistus.up megistus.down megistus.gates","name":"loop-integration","src":"legis@4b6ac84:skills/legis/references/Legis.json:340"}
<!-- end book:5485f6ea07b3dbba2714 -->
<!-- begin book:c7d75519d1592cdb0d3e@e5d93881ce6294d54cbec475598daafd7b11c782af13eb61010af7aa0d8c3e70 -->
{"form":"@plan","kind":"rule","means":"megistus.lower_plan megistus.up megistus.down megistus.plan","name":"loop-plan","src":"legis@4b6ac84:skills/legis/references/Legis.json:341"}
<!-- end book:c7d75519d1592cdb0d3e -->
<!-- begin book:cfe8184f5ceb6115b75b@4c4135dba4a1b83b7bc579be45b531bf6dd139ea497c52817a5ae8ce1c29c43f -->
{"form":"@code","kind":"rule","means":"megistus.lower_code megistus.up megistus.down megistus.code","name":"loop-code","src":"legis@4b6ac84:skills/legis/references/Legis.json:342"}
<!-- end book:cfe8184f5ceb6115b75b -->
<!-- begin book:a18c0facc5cac7cbd316@e2e337e0075f76f4dd7965cd93d03212e954a1fe16a673374036cda7f51d4f69 -->
{"form":"@wire","kind":"rule","means":"megistus.trace_wire megistus.up megistus.down megistus.wire_gate","name":"loop-wire","src":"legis@4b6ac84:skills/legis/references/Legis.json:343"}
<!-- end book:a18c0facc5cac7cbd316 -->
<!-- begin book:084714e0440d6fb12f29@5efc61276d48184e7ea4e3d0ac0b24ad1289e232d659c6e8cca2ac3689886b75 -->
{"form":"@root","kind":"rule","means":"megistus.root megistus.up megistus.down megistus.gates","name":"loop-root","src":"legis@4b6ac84:skills/legis/references/Legis.json:344"}
<!-- end book:084714e0440d6fb12f29 -->
<!-- begin book:afdd0c8c616b16a94567@4e681e5763ecec31ebec8ccde12aa24bf88b2b64c585c7a0b5f2e5ca5e4cfec9 -->
{"form":"@repair","kind":"rule","means":"megistus.repair_premise megistus.up megistus.down megistus.gates","name":"loop-repair","src":"legis@4b6ac84:skills/legis/references/Legis.json:345"}
<!-- end book:afdd0c8c616b16a94567 -->
<!-- begin book:7e70b5fc6877ebe40ea0@0a8a3c8055626fdb52869574fde468ebd8c6fe63fcaea9f84be0a42345a48f1c -->
{"form":"@reader","kind":"rule","means":"megistus.reader megistus.up megistus.down megistus.gates","name":"loop-reader","src":"legis@4b6ac84:skills/legis/references/Legis.json:346"}
<!-- end book:7e70b5fc6877ebe40ea0 -->
<!-- begin book:5a0e2abd91c14c152bf0@35ecb7de4fc4f95be9ae9d56c7c78c753391d089ed33f1bf1339ede82d167d4d -->
{"form":"@join","kind":"rule","means":"megistus.join megistus.up megistus.down megistus.gates","name":"loop-join","src":"legis@4b6ac84:skills/legis/references/Legis.json:347"}
<!-- end book:5a0e2abd91c14c152bf0 -->

## Operators

<!-- begin book:7b9d743a4b6528ba6ccd@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd -->
{"does":"Pick the one next move at a settled boundary.","kind":"op","name":"ada.checkpoint","patron":"Lovelace","src":"lovelace@ad7087a:skills/lovelace/SKILL.md:20"}
<!-- end book:7b9d743a4b6528ba6ccd -->
<!-- begin book:b00559162a7346b53284@fba564f2815ce1f8300169969b680dcc9a3d5de97cc430e326893354a135d4c6 -->
{"kind":"in","name":"ada.checkpoint.instruction","op":"ada.checkpoint","src":"lovelace@ad7087a:skills/lovelace/SKILL.md:65","type":"position, ticket, predictions, allowance"}
<!-- end book:b00559162a7346b53284 -->
<!-- begin book:706c4e90bbe55d795628@3b69b3136674bfcd706b1d12f853e18b7c0fe76c2b02eadd34aeae297034ac8e -->
{"kind":"in","name":"ada.checkpoint.evidence","op":"ada.checkpoint","src":"lovelace@ad7087a:skills/lovelace/SKILL.md:20","type":"what settled since the last look"}
<!-- end book:706c4e90bbe55d795628 -->
<!-- begin book:9b01837d776628bd631a@ef2e78ad6b5ae74350089520a9bb030aa79a0f399f5e933e33b4e123fb463470 -->
{"kind":"out","name":"ada.checkpoint.decision","op":"ada.checkpoint","src":"lovelace@ad7087a:skills/lovelace/SKILL.md:76","values":["dispatch","accept","repeat","heal","blocked","released","stall","material_rivals","terminal_hold","descendants_required"]}
<!-- end book:9b01837d776628bd631a -->
<!-- begin book:68d605f8d7796c3ffe7b@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0 -->
{"does":"Say what happened when a run stops, from witnesses only. Never repairs.","kind":"op","name":"ariadne.audit","patron":"Ariadne","src":"ariadne@6931d30:skills/ariadne/SKILL.md:8"}
<!-- end book:68d605f8d7796c3ffe7b -->
<!-- begin book:acc700aa1c23b98934f1@006c2a24d7575b22e76822b4f27dda5dced18f68cda6996acc4146ff2efd48e6 -->
{"kind":"in","name":"ariadne.audit.session","op":"ariadne.audit","outside":["horus"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"stopped session state"}
<!-- end book:acc700aa1c23b98934f1 -->
<!-- begin book:0ed140b5fe3ffb3bb0d5@895cad8d03e07bd6e180c4480ff46b2ef47d8e4e3639c23d9160a01d457658b4 -->
{"kind":"in","name":"ariadne.audit.report","op":"ariadne.audit","src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"central report"}
<!-- end book:0ed140b5fe3ffb3bb0d5 -->
<!-- begin book:34d2b98a6bf809226e80@24a70ca959ae2df9a4535c2f3721db5e36d147aef6c2957b5552f7a0ceefaf0c -->
{"kind":"in","name":"ariadne.audit.canaries","op":"ariadne.audit","src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"canary records"}
<!-- end book:34d2b98a6bf809226e80 -->
<!-- begin book:e6142d936da231497172@09661cb323bfd6f04f2a9009a56c03d4ae64f8e84ee06bdbd6292729d39ceeaa -->
{"kind":"in","name":"ariadne.audit.spec","op":"ariadne.audit","src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"spec slices"}
<!-- end book:e6142d936da231497172 -->
<!-- begin book:1a7b8f6da5ffdabd842c@9d23f838ac16d38e02c95009c2510f8fd52bacf35acae0fb473e97fce7f99b80 -->
{"kind":"in","name":"ariadne.audit.ast","op":"ariadne.audit","outside":["horus"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:8","type":"the keyed step nodes the run wrote, walked back to the specification"}
<!-- end book:1a7b8f6da5ffdabd842c -->
<!-- begin book:20ef20658d7e5f7ed412@01efc2c72afa788937c0221ba0d3bdd0aa39e8e55a0b40a399beef793c151b3d -->
{"kind":"in","name":"ariadne.audit.asked","op":"ariadne.audit","outside":["owner"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:14","type":"the owner asking"}
<!-- end book:20ef20658d7e5f7ed412 -->
<!-- begin book:d032c21047ef4ad09b87@19e4d8d8c92589e37f6957490c63225bafabb27b4055370c50e2da2adf5da99b -->
{"kind":"out","name":"ariadne.audit.state","op":"ariadne.audit","outside":["owner"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:29","values":["Running","Deadlocked","Dropped","Timed-Out-Unreconciled","Silent-Complete"]}
<!-- end book:d032c21047ef4ad09b87 -->
<!-- begin book:d42ae0b993c2b9e72348@15250b057ac531b611708d6cd84666086df783cdbb3c76e117db5dc8cc209f53 -->
{"kind":"out","name":"ariadne.audit.canary_status","op":"ariadne.audit","outside":["owner"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:51","values":["Valid-Green","Valid-Red","Non-Discriminating","Stale","Blocked","Missing"]}
<!-- end book:d42ae0b993c2b9e72348 -->
<!-- begin book:f480ea8ec34ccd5eff26@9899e6a5f21d11b037bad0e71f1ef926e24193ac701e24716f555302173dbce5 -->
{"kind":"out","name":"ariadne.audit.class","op":"ariadne.audit","outside":["owner"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:63","values":["Spec Hole (Undisclosed)","Spec Hole (Undetermined)","Regression (Direct)","Regression (Collateral)","Never-Built","Evidence Defect","Substrate Drift","Open"]}
<!-- end book:f480ea8ec34ccd5eff26 -->
<!-- begin book:8a2d52387cff5ef32034@415d95eb2c08614e68b4a457514b618d45f07435b4e1086469d9401b2a0ed187 -->
{"kind":"out","name":"ariadne.audit.next_action","op":"ariadne.audit","outside":["owner","horus"],"src":"ariadne@6931d30:skills/ariadne/SKILL.md:109","values":["wait","revise spec","fix test","reopen and repair","fetch the named witness","the owner decides"]}
<!-- end book:8a2d52387cff5ef32034 -->
<!-- begin book:24205ae40319f117ce90@8113a4c72b887f3b0072438c1c96050f7df53a1009f731029758c2da98e960d9 -->
{"kind":"out","name":"ariadne.audit.ruling","op":"ariadne.audit","src":"ariadne@6931d30:skills/ariadne/SKILL.md:96","type":"the whole record"}
<!-- end book:24205ae40319f117ce90 -->
<!-- begin book:5aa52e61fa2bcd31358b@3dce8f6ec17fe32ab6112187cf2accb479e88edf72e1ca50965bc86d9dbc5c8d -->
{"does":"Expected reads against actual reads at each consumption.","kind":"op","name":"canary.observe","patron":"Canary","src":"canary@7a5ff87:skills/canary/SKILL.md:13"}
<!-- end book:5aa52e61fa2bcd31358b -->
<!-- begin book:983ba79b09f50ba71d2b@913e74a17641743e783fcbdb2ec2c9568ba5614f89c1457f614083643d52b682 -->
{"kind":"in","name":"canary.observe.placement","op":"canary.observe","src":"canary@7a5ff87:skills/canary/SKILL.md:12","type":"producer, recipient, expected effect, revision"}
<!-- end book:983ba79b09f50ba71d2b -->
<!-- begin book:13a06cd710c6d1615c13@5506e6f97efa33b2dfddde4592c2ac857c94a3a473edd92e8a0db90c5fce70f5 -->
{"kind":"in","name":"canary.observe.read","op":"canary.observe","outside":["host"],"src":"canary@7a5ff87:skills/canary/SKILL.md:15","type":"exact bytes the real recipient read"}
<!-- end book:13a06cd710c6d1615c13 -->
<!-- begin book:e3d79ebe4bd4f90b0ae3@defc3d81f4a940d7c6232a2b813156b757d8735e854fa632176cbfe0d61f1ef7 -->
{"kind":"out","name":"canary.observe.matrix","op":"canary.observe","src":"canary@7a5ff87:skills/canary/SKILL.md:20","type":"missing, failed, unexpected and qualified placements"}
<!-- end book:e3d79ebe4bd4f90b0ae3 -->
<!-- begin book:e535bf3668fcd711b25b@98a4227345b7bc13e2e6ab0fe21eaa8ce26f3c08fad07f62d41fcd9a330e9db3 -->
{"does":"Verify and bind the pinned Patrons and the instruction book.","kind":"op","name":"chiron.install","patron":"Chiron","src":"chiron-constellation@e9c387e:skills/chiron-constellation/SKILL.md:8"}
<!-- end book:e535bf3668fcd711b25b -->
<!-- begin book:de21622bc15699bec055@3a0e96219b0f26393d9701825d6a46b5f185f4ec21204d05948335473d929d02 -->
{"kind":"in","name":"chiron.install.package","op":"chiron.install","outside":["owner"],"src":"chiron-constellation@e9c387e:skills/chiron-constellation/SKILL.md:8","type":"locked repositories at commits, with file hashes"}
<!-- end book:de21622bc15699bec055 -->
<!-- begin book:898a181fc4d2c8df8bd7@12b860b77f89ea868db7fb94de41ad80e6172a68467c5056a61c5369725ceec2 -->
{"kind":"out","name":"chiron.install.universe","op":"chiron.install","src":"chiron-constellation@e9c387e:skills/chiron-constellation/SKILL.md:14","type":"active binding snapshot"}
<!-- end book:898a181fc4d2c8df8bd7 -->
<!-- begin book:1439ec878ecdfe4f177c@ad0202cfc7edd553ddb8f49a6629a35596911a87911f954ab3e8a191177b3ae6 -->
{"does":"A fresh actor who produced nothing judges the finished artifact.","kind":"op","name":"examiner.independent","patron":"Horus","src":"horus@1481574:skills/horus/scripts/legis_host.py:36"}
<!-- end book:1439ec878ecdfe4f177c -->
<!-- begin book:1506e5170bb2669fbdf4@93c098d3db41996aebb2447fff2e4006e75be82ed093f5c57d19f40c4ea4e6d2 -->
{"kind":"in","name":"examiner.independent.artifact","op":"examiner.independent","outside":["horus"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:36","type":"the assembled product and report"}
<!-- end book:1506e5170bb2669fbdf4 -->
<!-- begin book:baf98b6eba68dc4ccf01@47218ba661566e51fd6072ba1abef19e05e332b18fb6efa8683e3815176816ed -->
{"kind":"out","name":"examiner.independent.report","op":"examiner.independent","outside":["horus"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:36","type":"verdict with an independent witness"}
<!-- end book:baf98b6eba68dc4ccf01 -->
<!-- begin book:8fc28b42e09b6c9a149b@beb7d4876eacf5784045122e0183dcea7f5d808ea0503c62ce0caf7678b04e1f -->
{"does":"Downward way. UNCONFIRMED whether this is expansion or runs inside each mode.","kind":"op","name":"hecate.down","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2"}
<!-- end book:8fc28b42e09b6c9a149b -->
<!-- begin book:3361226bd889d2e39dbe@bd3f7079a9e80d94a6194e036bba33bea5f2ff8596181c14e469b0584e39a232 -->
{"kind":"in","name":"hecate.down.artifact","op":"hecate.down","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","type":"the thing worked on"}
<!-- end book:3361226bd889d2e39dbe -->
<!-- begin book:fc71ff202051b3fbef9c@519a3e9d6e5eb24a135fff39e3b43a13a68abd8dedbe79f1399275a7aa21f396 -->
{"kind":"out","name":"hecate.down.result","op":"hecate.down","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","type":"the artifact after this way"}
<!-- end book:fc71ff202051b3fbef9c -->
<!-- begin book:90fa1d8068984cc81097@ac2689845cf7d09b613731946a15731f37e7fcf9baf624bf34792be71b603a16 -->
{"does":"Testgen only: list once the cases the tests must cover.","kind":"op","name":"hecate.enumerate","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:15"}
<!-- end book:90fa1d8068984cc81097 -->
<!-- begin book:1dff2e5be18b1077ff13@6ed9e2368412b1c92973520691d07c2f3ba956a79eb773c5c5b7d88f667e6ca2 -->
{"kind":"in","name":"hecate.enumerate.slice","op":"hecate.enumerate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:15","type":"one epoch spec slice"}
<!-- end book:1dff2e5be18b1077ff13 -->
<!-- begin book:967e6b51a5a1d4c92743@7a316a71a936c13345049361b98b5bd71a399fd3b6465dfdb1732879781b27eb -->
{"kind":"out","name":"hecate.enumerate.case_list","op":"hecate.enumerate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:15","type":"bounded case tree, each leaf naming a spec line"}
<!-- end book:967e6b51a5a1d4c92743 -->
<!-- begin book:f9b514a7b15363016569@b67a40826f1508db5bdf73fdc8379918399f5723462c94a489593e4592c017a1 -->
{"does":"Expansion, the default mode: is everything required present, supported and current.","kind":"op","name":"hecate.expand","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9"}
<!-- end book:f9b514a7b15363016569 -->
<!-- begin book:a9d2cd35c7f3fc2d4f6a@c0645912abc76a8aa87b491084423ea3b62e9c2359be48e5da84829891a37d72 -->
{"kind":"in","name":"hecate.expand.charter","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:75","type":"scope, sources, predicates, authority, bounds, stop policy"}
<!-- end book:a9d2cd35c7f3fc2d4f6a -->
<!-- begin book:b5517a58bf971efbeb34@523621ec684f0ae818c784c5a054f3916af0483817b9fce081bfb866116bfe48 -->
{"kind":"in","name":"hecate.expand.artifact","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:59","type":"the thing to expand"}
<!-- end book:b5517a58bf971efbeb34 -->
<!-- begin book:529c1ac7c75ab43592ce@57f7cde199444c581eb2e8d78579cd09ef2205ef67970bf7c2189a26aa36f44d -->
{"kind":"out","name":"hecate.expand.artifact","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:200","type":"the artifact in its natural form"}
<!-- end book:529c1ac7c75ab43592ce -->
<!-- begin book:ade19ae7f70044f3469e@0919134640e5e3c4931c3572915dc1904fe3ef3fa686b297d0dd493830d0807b -->
{"kind":"out","name":"hecate.expand.outcome","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:183","values":["CONVERGED_AT_SCOPE","BOUNDED_HANDOFF","BLOCKED","BUDGET_STOP","STAGNATION","OSCILLATION","EMPTY_SCOPE","INTEGRITY_FAILURE"]}
<!-- end book:ade19ae7f70044f3469e -->
<!-- begin book:f5e3cbeef82f685a586f@ca69cf84e1d3e13d71eb45629439c1766fdc9f63bfab79fc48dee6ea379a3ffa -->
{"kind":"out","name":"hecate.expand.ledger","op":"hecate.expand","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:200","type":"registry, receipts, correspondence, residuals"}
<!-- end book:f5e3cbeef82f685a586f -->
<!-- begin book:13e1f56a995b1c71ab50@e505993dbf31729273a7d96a4558524cfcd226cc228c598a51155cfed393bab8 -->
{"does":"Reduction: can anything be removed, merged or rebuilt more cheaply. Needs authorization.","kind":"op","name":"hecate.reduce","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9"}
<!-- end book:13e1f56a995b1c71ab50 -->
<!-- begin book:dcb62551c0691c70866d@e3ae33d4594b161bf9536b3962bc43c37c67e808ad068e0521868b6055eff8c7 -->
{"kind":"in","name":"hecate.reduce.artifact","op":"hecate.reduce","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:59","type":"the parent artifact"}
<!-- end book:dcb62551c0691c70866d -->
<!-- begin book:5bb806cd165d4bb3f821@5ab4c885a2555ca7a562e48282c694d090994c307741cb6b6acafe4bc28c36c3 -->
{"kind":"in","name":"hecate.reduce.preservation","op":"hecate.reduce","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:87","type":"preservation obligations and cost ordering"}
<!-- end book:5bb806cd165d4bb3f821 -->
<!-- begin book:980faa21d7869dc7e6be@e8c1857c1111d71834d84430254ac60c58f068e4a1f95738562a6cf1eb7ef4dd -->
{"kind":"in","name":"hecate.reduce.authorization","op":"hecate.reduce","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:9","values":["given","absent"]}
<!-- end book:980faa21d7869dc7e6be -->
<!-- begin book:fd75a387fd4ce338acc5@55196f9f3169de72105e273f0c79a05b0072f9ec3defe1b10fe2dc08b7a8bc92 -->
{"kind":"out","name":"hecate.reduce.candidate","op":"hecate.reduce","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/SKILL.md:131","type":"reduced artifact with tombstones"}
<!-- end book:fd75a387fd4ce338acc5 -->
<!-- begin book:09638795531a53f45e47@0a0becb2cf92358cacb436f2e1c6e11d3ed94b6177c9ced694da1248b9f22032 -->
{"does":"Upward way. UNCONFIRMED whether this is reduction or runs inside each mode.","kind":"op","name":"hecate.up","patron":"Triple Hecate","src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2"}
<!-- end book:09638795531a53f45e47 -->
<!-- begin book:acaa1f79dd15649fe128@ea853b29061f31f32f802c2cf735b135286225f15927231dfe9bf0598ae70543 -->
{"kind":"in","name":"hecate.up.artifact","op":"hecate.up","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","type":"the thing worked on"}
<!-- end book:acaa1f79dd15649fe128 -->
<!-- begin book:cf2ad68f2b6924f732f0@6bbe963f285b2ef0d9afe5b395ee53fb9cc3c8c3aea58302bc2dccfc7549a586 -->
{"kind":"out","name":"hecate.up.result","op":"hecate.up","outside":["owner"],"src":"triple-hecate@e3e8ad7:skills/triple-hecate/references/triple_hecate.md:2","type":"the artifact after this way"}
<!-- end book:cf2ad68f2b6924f732f0 -->
<!-- begin book:cb5fc96d25766fe420d9@aa8e22a35032c797ae6df0de433c4f570923f501792958e673332f6b711d3c73 -->
{"does":"Carry an Ariadne ruling out: send it to its recipient, bar repair while it holds, reopen dependent claims.","kind":"op","name":"horus.audit_ruling","patron":"Horus","src":"horus@1481574:skills/horus/scripts/legis_host.py:1209"}
<!-- end book:cb5fc96d25766fe420d9 -->
<!-- begin book:c3a191f1ab96f0b5132b@c326a9dda6eaac98d4ac01c2d73fa2b043d178084e5ed960a1b45b1c438b047d -->
{"kind":"in","name":"horus.audit_ruling.record","op":"horus.audit_ruling","src":"horus@1481574:skills/horus/scripts/legis_host.py:1209","type":"ruling record"}
<!-- end book:c3a191f1ab96f0b5132b -->
<!-- begin book:b0329ae75e97c97b11a9@f62b9f68d1c40659286bd23277ecf30b216fb5d99abdafcc1819a06802b0a43a -->
{"kind":"out","name":"horus.audit_ruling.allowed","op":"horus.audit_ruling","src":"horus@1481574:skills/horus/scripts/legis_host.py:646","values":["true","false"]}
<!-- end book:b0329ae75e97c97b11a9 -->
<!-- begin book:8ec3649af03abb9829a6@91ce2516ff2825cc5f1c2adec092c2f9c349edcccef19d57f5de1ade6d4634a8 -->
{"kind":"out","name":"horus.audit_ruling.mail","op":"horus.audit_ruling","outside":["owner","host"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:1209","type":"the next action, to the named recipient"}
<!-- end book:8ec3649af03abb9829a6 -->
<!-- begin book:f50af43fb34dbb598269@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b -->
{"does":"Send one position to its worker with its own slice, and take the return.","kind":"op","name":"horus.dispatch","patron":"Horus","src":"horus@1481574:skills/horus/scripts/legis_host.py:864"}
<!-- end book:f50af43fb34dbb598269 -->
<!-- begin book:c0bf51404600e531d293@4bfbaf5b22a2a3bc9e44bda6f8c0c89f93512cc9c0f1c2f33c19081e802ef405 -->
{"kind":"in","name":"horus.dispatch.rail","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:864","type":"compiled positions"}
<!-- end book:c0bf51404600e531d293 -->
<!-- begin book:cd022c59c2cbc374a1fd@4a3aefc1057d6141dfa5580fc44abae08a766e7d62de19f4ab976ecfea8ad719 -->
{"kind":"in","name":"horus.dispatch.universe","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:864","type":"bound Patrons"}
<!-- end book:cd022c59c2cbc374a1fd -->
<!-- begin book:5280f2c957c140792e66@d258053645935a17711d520e76efbbf9f40515782c8ca91114aab647a8f71dce -->
{"kind":"in","name":"horus.dispatch.packets","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:256","type":"keyed slices by epoch"}
<!-- end book:5280f2c957c140792e66 -->
<!-- begin book:f8812ece2e2d0c42f3b1@d62acdedc5eb786bdae33627e4a384fff7d9700d2f587f80abfc432a80323e28 -->
{"kind":"in","name":"horus.dispatch.decision","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:936","type":"continuation decision"}
<!-- end book:f8812ece2e2d0c42f3b1 -->
<!-- begin book:dabff26df02e241b6dfe@33ae8f7ece45efb1a57cbbedae0b52e4be0596cd509a65d5ecc7b2e9fde60e4b -->
{"kind":"out","name":"horus.dispatch.frame","op":"horus.dispatch","src":"horus@1481574:skills/horus/scripts/legis_host.py:873","type":"ticket, address, attempt, inputs, slice"}
<!-- end book:dabff26df02e241b6dfe -->
<!-- begin book:bdfe360e83b2821eeb0e@8b71810e6ea59c8da4bb5c57d9b65744f8d16245b4f1a8251645ff35f59c0faf -->
{"kind":"out","name":"horus.dispatch.keys","op":"horus.dispatch","outside":["host"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:835","type":"script, slice and doctrine keys each call held"}
<!-- end book:bdfe360e83b2821eeb0e -->
<!-- begin book:6f1349d5bd9fc3ab3494@fc3e324f5137279c752b64691eda290e78a323c59709ff8ebb963f0e325d6ba3 -->
{"kind":"out","name":"horus.dispatch.note","op":"horus.dispatch","outside":["owner"],"src":"horus@1481574:skills/horus/scripts/legis_host.py:726","type":"plain line in the run record"}
<!-- end book:6f1349d5bd9fc3ab3494 -->
<!-- begin book:18e434840fa8b3fa0034@8201812ed7621205434acff7a616b0ed8045e7245b86dd8367c2c663e4126cdb -->
{"does":"Flash Healing: the smallest correction at the owning epoch.","kind":"op","name":"horus.heal","patron":"Horus","src":"horus@1481574:skills/horus/scripts/legis_host.py:1325"}
<!-- end book:18e434840fa8b3fa0034 -->
<!-- begin book:cef1e5bcd7327c3104c0@a4f2252c00dd45904cc3277a7ca4a93b559fbba99b6815d7beddeb6b7bf3e077 -->
{"kind":"in","name":"horus.heal.finding","op":"horus.heal","src":"horus@1481574:skills/horus/scripts/legis_host.py:1325","type":"finding with owner and readers"}
<!-- end book:cef1e5bcd7327c3104c0 -->
<!-- begin book:e59440c212ea1f58e746@3ce06f82116d0d89746672d473471f2a4826dfcaffac287bc793753b7503dcae -->
{"kind":"in","name":"horus.heal.ruling","op":"horus.heal","src":"horus@1481574:skills/horus/scripts/legis_host.py:1268","values":["allowed","not allowed"]}
<!-- end book:e59440c212ea1f58e746 -->
<!-- begin book:617a1b96c75d29fc4f29@9e75e48a338e7f2227402802fe877e2c54a070d5b26e4fae66a5cb6715adfa8f -->
{"kind":"out","name":"horus.heal.revision","op":"horus.heal","src":"horus@1481574:skills/horus/scripts/legis_host.py:1356","type":"new current revision of the owner epoch"}
<!-- end book:617a1b96c75d29fc4f29 -->
<!-- begin book:588241d329b0bc460ee0@6d6ae73aa6ae6067240ef2479f77fef07e491574ef3429970521061feddf7ac7 -->
{"does":"Central report: every test, blank run and wiring check, one report.","kind":"op","name":"horus.run_suite","patron":"Legis script","src":"legis@4b6ac84:skills/legis/scripts/report.py:1"}
<!-- end book:588241d329b0bc460ee0 -->
<!-- begin book:352f4b4dea97eeeb05a4@d1b7a62ea560c0feaa38d164ddea822c908927f6044468d6e8443bf59371dcaa -->
{"kind":"in","name":"horus.run_suite.tests","op":"horus.run_suite","src":"legis@4b6ac84:skills/legis/scripts/report.py:1","type":"frozen tests"}
<!-- end book:352f4b4dea97eeeb05a4 -->
<!-- begin book:1a81c2c3fde26777ebce@f47125a7b4857d0d0380e4f93098abbf40e6f2854848ab6ac77f2924a8221a6f -->
{"kind":"in","name":"horus.run_suite.source","op":"horus.run_suite","src":"legis@4b6ac84:skills/legis/scripts/report.py:1","type":"code under test"}
<!-- end book:1a81c2c3fde26777ebce -->
<!-- begin book:d6ee7cad61e9c60480b5@1ffc6f2110bb7307fb2228c244a01dfd60cf08538677573037eef2c49184069f -->
{"kind":"in","name":"horus.run_suite.plan","op":"horus.run_suite","outside":["host"],"src":"legis@4b6ac84:skills/legis/scripts/report.py:18","type":"features, modules, edges"}
<!-- end book:d6ee7cad61e9c60480b5 -->
<!-- begin book:0565cc92dd430da00782@4ce045525f681bc874f35b029ebb6657bf8263d6a86af1c55337af232712ce92 -->
{"kind":"out","name":"horus.run_suite.report","op":"horus.run_suite","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/report.py:529","type":"rows with status green, red, hollow or not_run"}
<!-- end book:0565cc92dd430da00782 -->
<!-- begin book:11415ec2de80a83d87ea@499e296bff1d672d74174c17c1871f0f8cef9760df78c7cd137da6d68f615ecf -->
{"kind":"out","name":"horus.run_suite.red","op":"horus.run_suite","src":"legis@4b6ac84:skills/legis/scripts/report.py:3","type":"failing test, error and code it touches"}
<!-- end book:11415ec2de80a83d87ea -->
<!-- begin book:1697cdd87b34604155e0@c647368b0efbfcbb9db8643a53f006d03679e4c5861cfb89b1c68c1346b76949 -->
{"kind":"out","name":"horus.run_suite.canaries","op":"horus.run_suite","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/report.py:12","values":["red","missing","changed"]}
<!-- end book:1697cdd87b34604155e0 -->
<!-- begin book:a04baa6d097c8a3cc554@bc9020dd6295b790ef97ca567fdca63f81ca41dc3a4ab55a2a313347c5c96c0a -->
{"does":"Find the failing function, try small patches, keep one that passes.","kind":"op","name":"horus.spot_heal","patron":"Legis script","src":"legis@4b6ac84:skills/legis/scripts/spot_heal.py:1"}
<!-- end book:a04baa6d097c8a3cc554 -->
<!-- begin book:7712a2923bc1a4a4ce1f@b661e82df56f2c0df0e48b5a24ae005b7cb9584aea42473c93e929bf4520b534 -->
{"kind":"in","name":"horus.spot_heal.red","op":"horus.spot_heal","src":"legis@4b6ac84:skills/legis/scripts/spot_heal.py:1","type":"failing test and error"}
<!-- end book:7712a2923bc1a4a4ce1f -->
<!-- begin book:ba7bd2f56922fbc40cb2@fdbf7e8f8628b9d1c51884b9c5842b90d3628cdbeeb733b9ca7a378d784a7cf1 -->
{"kind":"out","name":"horus.spot_heal.status","op":"horus.spot_heal","src":"legis@4b6ac84:skills/legis/scripts/spot_heal.py:13","values":["healed","set_aside","no_node"]}
<!-- end book:ba7bd2f56922fbc40cb2 -->
<!-- begin book:5dd16260e98cccc7221d@1e934d85ad80879ce3d37a62e7e3a089f04b612e7777dbe9554d10ec4846e7e4 -->
{"kind":"out","name":"horus.spot_heal.patched","op":"horus.spot_heal","src":"legis@4b6ac84:skills/legis/scripts/spot_heal.py:4","type":"the one replaced function"}
<!-- end book:5dd16260e98cccc7221d -->
<!-- begin book:a314175e9aa899c91298@0ec23a0052cc3db94e422b6a7fec5976b5e856232b03a2a8be427fbe2b7d4cb0 -->
{"does":"State what would count as the promise being kept, both directions.","kind":"op","name":"jacquard.rubric","patron":"Jacquard","src":"Jacquard@5fa4a93:skills/jacquard/SKILL.md:12"}
<!-- end book:a314175e9aa899c91298 -->
<!-- begin book:08df65402d3999298838@586c50e2de6d37c665f2c0cac670e46c48da7a27cd8a4211ef4a029848a18dcd -->
{"kind":"in","name":"jacquard.rubric.commission","op":"jacquard.rubric","outside":["owner"],"src":"Jacquard@5fa4a93:skills/jacquard/SKILL.md:12","type":"literal source, revision, amendments"}
<!-- end book:08df65402d3999298838 -->
<!-- begin book:e8acdecea890beb5c670@6d4081f824afea2e0ae4c5cd07474b00f6683b01b28bdadf3f78c893cdc06c3d -->
{"kind":"out","name":"jacquard.rubric.rows","op":"jacquard.rubric","src":"Jacquard@5fa4a93:skills/jacquard/SKILL.md:49","values":["satisfied","contradicted","open","inapplicable"]}
<!-- end book:e8acdecea890beb5c670 -->
<!-- begin book:8ef20d562cc1a1fee1fb@97c1fc15f2ad978759286c8ae6598de8db93cdaee4c1e0856796d876616b3145 -->
{"does":"Rival readings that change a decision: shared work and one telling check.","kind":"op","name":"janus.compare","patron":"Janus","src":"janus@20d8e39:skills/janus/SKILL.md:10"}
<!-- end book:8ef20d562cc1a1fee1fb -->
<!-- begin book:9c0a1a91599e092e9f64@5f9b4c8ece9df546fa2fe7a6e1506b28257739d0e0e00f42b62a76c37d92d002 -->
{"kind":"in","name":"janus.compare.frame","op":"janus.compare","outside":["owner","horus"],"src":"janus@20d8e39:skills/janus/SKILL.md:14","type":"choice, authority, rules, rival worlds, observations"}
<!-- end book:9c0a1a91599e092e9f64 -->
<!-- begin book:5362405463effaa1eb44@73d1cf0c89b48d2f0545fd8056d794a70b31c14b075b736eb811ceb43009960f -->
{"kind":"out","name":"janus.compare.ruling","op":"janus.compare","outside":["horus"],"src":"janus@20d8e39:skills/janus/SKILL.md:28","values":["bounded","gap","conflict","no-survivor"]}
<!-- end book:5362405463effaa1eb44 -->
<!-- begin book:be6abc6daa58c4520883@d1f73da642542964afae24b922b1bc01c4e24ce2080893654312d36d3d7de15b -->
{"does":"Split a specification into keyed pieces; give each epoch only what it reaches.","kind":"op","name":"legis.admit","patron":"Legis","src":"legis@4b6ac84:skills/legis/scripts/slices.py:1"}
<!-- end book:be6abc6daa58c4520883 -->
<!-- begin book:ab10d313b791f33a2976@b5822e4c5918a7df2c735c3a7cd953090ebf34244419403828b352be25af6a47 -->
{"kind":"in","name":"legis.admit.spec","op":"legis.admit","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/slices.py:1","type":"markdown specification bytes"}
<!-- end book:ab10d313b791f33a2976 -->
<!-- begin book:9853eda9bf987c5aaf6f@27bb95cb0886d5c8f8f779e87488dc69a38fd85c03f823a037bec4924ebc32ba -->
{"kind":"in","name":"legis.admit.cite","op":"legis.admit","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/slices.py:11","type":"cited specification, when the spec cites one"}
<!-- end book:9853eda9bf987c5aaf6f -->
<!-- begin book:680de1a776c86fe8a015@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64 -->
{"kind":"out","name":"legis.admit.slice","op":"legis.admit","src":"legis@4b6ac84:skills/legis/scripts/slices.py:355","type":"key@revision list for one epoch and its text"}
<!-- end book:680de1a776c86fe8a015 -->
<!-- begin book:2f2f72a4dabee1dd2802@79bb25d80b01a9f2678ef2a4d50facdabc4321875017467ded8adab6a11ca3f6 -->
{"kind":"out","name":"legis.admit.gaps","op":"legis.admit","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/slices.py:222","type":"list of reasons not to dispatch; empty admits"}
<!-- end book:2f2f72a4dabee1dd2802 -->
<!-- begin book:b6d835f96f4a21ba70bf@31e2859e41439eccebb1111152be64793469bab88addec1d1a6f16089f9168b1 -->
{"does":"Expand the instruction book against one population into an ordered rail.","kind":"op","name":"legis.compile","patron":"Legis","src":"legis@4b6ac84:skills/legis/scripts/legis.py:1"}
<!-- end book:b6d835f96f4a21ba70bf -->
<!-- begin book:2e38b6772ad6adee0201@7a8139ebb507c2021e0f7d4f533669557e8a8a1f122836035c14fb8d9cc194c2 -->
{"kind":"in","name":"legis.compile.manifest","op":"legis.compile","outside":["host"],"src":"legis@4b6ac84:skills/legis/scripts/legis.py:25","type":"commission, authority, execution, cards, crossings"}
<!-- end book:2e38b6772ad6adee0201 -->
<!-- begin book:8e0ff9c954b283183f33@1775c7d9f876670fa33a08a1bca6266bd2fe803defcc3e622c0c40d4d3839556 -->
{"kind":"in","name":"legis.compile.book","op":"legis.compile","outside":["owner"],"src":"legis@4b6ac84:skills/legis/scripts/legis.py:8","type":"Legis.json"}
<!-- end book:8e0ff9c954b283183f33 -->
<!-- begin book:862ea79998843fd6670c@ad1a104afd7a41f8289959694e851a406401fea4f569c7bad1a02404d2957cdb -->
{"kind":"out","name":"legis.compile.rail","op":"legis.compile","src":"legis@4b6ac84:skills/legis/scripts/legis.py:40","type":"addressed instructions with prerequisites"}
<!-- end book:862ea79998843fd6670c -->
<!-- begin book:eb6a3b62cdbc79b3dcc0@8af97e9ff6ec111681fe4b585dca15a989d77cd26a1a4aa23db57817716f3b07 -->
{"does":"Downward: send the bounded assignment or smallest correction and reopen affected readers.","kind":"op","name":"megistus.down","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65"}
<!-- end book:eb6a3b62cdbc79b3dcc0 -->
<!-- begin book:bfe7028cb8a719c3a427@8de9e845f7c7f96bc8f996a1b0968b3fa04fe44e8b4e0c5d5f396949e4e368a4 -->
{"kind":"in","name":"megistus.down.counterexample","op":"megistus.down","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"counterexample from the upward way"}
<!-- end book:bfe7028cb8a719c3a427 -->
<!-- begin book:d38cb34f3f44431fc325@0b20c5693a9d0dcd974897dc52aee6cdffed2fc104871b835ef9eebf8eb6fed8 -->
{"kind":"out","name":"megistus.down.correction","op":"megistus.down","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"corrected assignment or candidate"}
<!-- end book:d38cb34f3f44431fc325 -->
<!-- begin book:1bcd58729e26735c6a5b@7a55978cfd0cc9f69577dbe42cfc94e8549d786bd2ca19dbfcdd9933808f792c -->
{"does":"Six judgments on one claim, up and down. Read-only.","kind":"op","name":"megistus.judge","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18"}
<!-- end book:1bcd58729e26735c6a5b -->
<!-- begin book:967c1efb53da38762a1d@0ade26d2d45452c271c92fad1b2ce207424c0cce887c7f4c732f01a6432b76c3 -->
{"kind":"in","name":"megistus.judge.claim","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","type":"one bounded claim with its evidence"}
<!-- end book:967c1efb53da38762a1d -->
<!-- begin book:0380d04ccb171c464366@ddb77b583383eb8077d4ff092083970b0ff64d407af5e4a6f72daa74b77ba9cf -->
{"kind":"out","name":"megistus.judge.G1-necessity","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:0380d04ccb171c464366 -->
<!-- begin book:66b5e983704fe98c7672@87b1ac6a5b1873cf68bbcb40dca4e94310eb3f497538c120978bc6f6e0437359 -->
{"kind":"out","name":"megistus.judge.G2-sufficiency","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:66b5e983704fe98c7672 -->
<!-- begin book:97269af4502f195044ab@76e306597d54989f99711a49746fb016bf73c737b6abbdb43ebb8946aa5eafb5 -->
{"kind":"out","name":"megistus.judge.G3-discrimination","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:97269af4502f195044ab -->
<!-- begin book:b70c42b79e8ba0536df4@36e76e35d4b4114e05ff88d90aec370c8ceec9a3abaca6b695acbd64ff35b364 -->
{"kind":"out","name":"megistus.judge.G4-composition","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:b70c42b79e8ba0536df4 -->
<!-- begin book:936c22d506db7a12167b@46822a388d1aa4f388b251a334117b8ae842e4019ade8a848441cd063544a844 -->
{"kind":"out","name":"megistus.judge.G5-reconstruction","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:936c22d506db7a12167b -->
<!-- begin book:ede7c54b9b373e2acf84@971dece67c457bf4875e9f0c8671d72300603e913be0cbd5743ca9860b3ee996 -->
{"kind":"out","name":"megistus.judge.G6-closure","op":"megistus.judge","outside":["horus"],"src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","values":["OPEN","PASS","FAIL","MISSING_EVIDENCE","STALE"]}
<!-- end book:ede7c54b9b373e2acf84 -->
<!-- begin book:12369d356d966e2beae9@628c0773880571a2a2ae153fecce7d668b5eb7765383a4f78c56f70a21de7418 -->
{"kind":"out","name":"megistus.judge.notes","op":"megistus.judge","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:18","type":"what failed, naming test, file and line"}
<!-- end book:12369d356d966e2beae9 -->
<!-- begin book:9aa9db20a0921e052af1@7724f1fc266bccc9578fa958e81f0ab6e6f4a65db9ae56bd66f98af075ff4af4 -->
{"does":"Lower to pseudocode and code against the frozen tests.","kind":"op","name":"megistus.lower","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:15"}
<!-- end book:9aa9db20a0921e052af1 -->
<!-- begin book:f3ddb22bcbf16f9390a8@1be98eb93ea83f0a5c8accdfad5699c8f670a1807bc2ff18f753a647a4bd0359 -->
{"kind":"in","name":"megistus.lower.slice","op":"megistus.lower","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:15","type":"one epoch spec slice"}
<!-- end book:f3ddb22bcbf16f9390a8 -->
<!-- begin book:1334d7dfecb42eb82ede@18a53261477b4985bd0e995a82d05add49dd7e6776c5c55274cb7242b77241a8 -->
{"kind":"in","name":"megistus.lower.tests","op":"megistus.lower","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:15","type":"frozen tests"}
<!-- end book:1334d7dfecb42eb82ede -->
<!-- begin book:940a3337b77266ebb4c5@cd39bc26db990294a46ca2b63a9d93e10c4a42769d2e7d27e9bc6a280edef3f0 -->
{"kind":"out","name":"megistus.lower.code","op":"megistus.lower","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:15","type":"implementation files"}
<!-- end book:940a3337b77266ebb4c5 -->
<!-- begin book:0f18da08de240c42f1a1@5b02adc8df7e8a11d83bff2b1c495f9fe49c38d47c54c7f7ab35d146102432e1 -->
{"does":"Fix only what the failed judgments name; never the judge.","kind":"op","name":"megistus.repair","patron":"Trismegistus","src":"legis@4b6ac84:skills/legis/references/PROCEDURE.md:26"}
<!-- end book:0f18da08de240c42f1a1 -->
<!-- begin book:22236445928bb9b8dd52@69d2d8f4ff7b11d6e70a17302817c7b6648b16198bd9626e8cc47a929c641e54 -->
{"kind":"in","name":"megistus.repair.failure","op":"megistus.repair","src":"legis@4b6ac84:skills/legis/references/PROCEDURE.md:26","type":"failed judgments and notes"}
<!-- end book:22236445928bb9b8dd52 -->
<!-- begin book:c817bd4adb1184342003@1a571ba85121bf30adf66d07694932273940db6cc2d57258e4ba4a0d87651a96 -->
{"kind":"out","name":"megistus.repair.changed","op":"megistus.repair","src":"legis@4b6ac84:skills/legis/references/PROCEDURE.md:26","type":"files changed"}
<!-- end book:c817bd4adb1184342003 -->
<!-- begin book:8697fc240dc77076d070@1030075674b41aa1735af5fddef400d2bb98a661701678340c9c36e4a1551a2b -->
{"does":"Derive executable tests before any candidate code.","kind":"op","name":"megistus.testgen","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:14"}
<!-- end book:8697fc240dc77076d070 -->
<!-- begin book:b6bdd3ab4976a85ea9a0@de3dd3e7e112628afbd2e79fcb5dcd71a4ebb53c988e9014cc1b8f420003bd2a -->
{"kind":"in","name":"megistus.testgen.slice","op":"megistus.testgen","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:14","type":"one epoch spec slice"}
<!-- end book:b6bdd3ab4976a85ea9a0 -->
<!-- begin book:f6fc5af80b8c5b8fc452@45eca84b02970624f5f563c5783ab9788d97bab483f365c0236cf51a1dbb1f65 -->
{"kind":"in","name":"megistus.testgen.case_list","op":"megistus.testgen","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:14","type":"bounded case tree"}
<!-- end book:f6fc5af80b8c5b8fc452 -->
<!-- begin book:9d2fcfbca91fa13f0ccb@12cfa7ab56e44cf53c9edc5c480be04d52b004d1cf3fe5b6e22d99428a1c58a1 -->
{"kind":"out","name":"megistus.testgen.tests","op":"megistus.testgen","src":"trismegistus@25a93b3:skills/trismegistus/SKILL.md:14","type":"frozen test files and independent oracle"}
<!-- end book:9d2fcfbca91fa13f0ccb -->
<!-- begin book:5aabac24623172b52359@622e0401372b6d572228c990b26f0bfcae895c4a13c1976cd4394f2b8c3fa5eb -->
{"does":"Upward: check what was actually produced and return evidence or the earliest counterexample.","kind":"op","name":"megistus.up","patron":"Trismegistus","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65"}
<!-- end book:5aabac24623172b52359 -->
<!-- begin book:0009f5d0a35a07002891@94b35c95a14edcea19395ec6b7fc45f2724144c86117fe69afbdac97440297ce -->
{"kind":"in","name":"megistus.up.claim","op":"megistus.up","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"candidate with its observed effects"}
<!-- end book:0009f5d0a35a07002891 -->
<!-- begin book:006c8473ecaa36f68c17@f1e17fb1708a0d564eb3ecd1944635b09ee7efb4ca9c34ee7bbb185262dd1031 -->
{"kind":"out","name":"megistus.up.counterexample","op":"megistus.up","src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"earliest counterexample, sent to the responsible premise"}
<!-- end book:006c8473ecaa36f68c17 -->
<!-- begin book:0bf0e527c68ae2439813@b327d84ca4be11d35f21c0ac09c4a306f69254353de53be3ec92235c6a1a7cba -->
{"kind":"out","name":"megistus.up.support","op":"megistus.up","outside":["owner"],"src":"trismegistus@25a93b3:skills/trismegistus/references/trismegistus.md:65","type":"evidence that the claim holds"}
<!-- end book:0bf0e527c68ae2439813 -->
<!-- begin book:f14350de4c635f87d22e@232a8fba115719959a6c04f4f5b1cc9c4f86f56396023cee6453c503373fc12f -->
{"does":"Earliest supported divergence over the whole settled population.","kind":"op","name":"reaper.inquire","patron":"Reaper","src":"reaper@95832e2:skills/reaper/SKILL.md:12"}
<!-- end book:f14350de4c635f87d22e -->
<!-- begin book:1134180bd1eb8255fc78@91b223fab8ef17c45a36eb26f7cbcd26c0f5f6cf88bf6a833e7aead94df4af12 -->
{"kind":"in","name":"reaper.inquire.matrix","op":"reaper.inquire","src":"reaper@95832e2:skills/reaper/SKILL.md:12","type":"complete observation matrix"}
<!-- end book:1134180bd1eb8255fc78 -->
<!-- begin book:bd09f4afa2a57671890a@b31d900e0dceb825aceaf7575dc6efa2d8b9021de0f5178d163bee8637794f28 -->
{"kind":"in","name":"reaper.inquire.ruling","op":"reaper.inquire","src":"reaper@95832e2:skills/reaper/SKILL.md:15","type":"an Ariadne ruling, when one exists"}
<!-- end book:bd09f4afa2a57671890a -->
<!-- begin book:278bad2183e13a12fb32@8924a1aba43e2fe4a319f5ef915c339ca1c85ca31a74ada7e3d9d21e44ffb7a2 -->
{"kind":"out","name":"reaper.inquire.finding","op":"reaper.inquire","src":"reaper@95832e2:skills/reaper/SKILL.md:18","type":"smallest corrective proposal with owner and keys"}
<!-- end book:278bad2183e13a12fb32 -->
<!-- begin book:b5d37e3ca83026f38368@8ba7b0c1ad656fec17e5ab91b8c16a7f52216613234911771655427815997945 -->
{"does":"Commit an approved passing patch once, with its receipt.","kind":"op","name":"supergit.complete","patron":"Supergit","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:102"}
<!-- end book:b5d37e3ca83026f38368 -->
<!-- begin book:9d0b7f344374e73eaec0@c5822368df87171eaebbd7c8a98f88ca08a0f9bb25b5d4ef236132df0c7647d5 -->
{"kind":"in","name":"supergit.complete.contract","op":"supergit.complete","outside":["owner","host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:92","type":"approved contract and passing receipt"}
<!-- end book:9d0b7f344374e73eaec0 -->
<!-- begin book:928546c031eafdb2cf12@5fc2c6fc05d76c7a080d30c37b482ca083b8e9d342cd5cf8729d87c32c9c6999 -->
{"kind":"out","name":"supergit.complete.commit","op":"supergit.complete","outside":["owner"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:102","type":"commit whose trailers carry the receipt"}
<!-- end book:928546c031eafdb2cf12 -->
<!-- begin book:24153d7e430e5dbb6a3f@6875cc96560c3e3558d4b44a02f4445ab4ba5e494595cbbc6ea1da3004d0114a -->
{"does":"Make the stable key and content revision every node carries.","kind":"op","name":"supergit.mint","patron":"Supergit","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:10"}
<!-- end book:24153d7e430e5dbb6a3f -->
<!-- begin book:43e8fed94995b2265659@f60b7890ac89f10ce43e7dfb910f42fbb773acaa699c3fbc3aea4332cd6d6c33 -->
{"kind":"in","name":"supergit.mint.tuple","op":"supergit.mint","outside":["host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:15","type":"namespace, kind, slug"}
<!-- end book:43e8fed94995b2265659 -->
<!-- begin book:528c37c036b7b3baff30@4ef05749f333b5271572b8de5ce26717a960849fa5f2baedbad5cd9e1786ce84 -->
{"kind":"in","name":"supergit.mint.payload","op":"supergit.mint","outside":["host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:17","type":"exact bytes or canonical JSON"}
<!-- end book:528c37c036b7b3baff30 -->
<!-- begin book:42b984e28d7ab60b8679@83f7f0e86efb239d6b0145d71462e9495c5afff0c6a9f605116611de97cbec00 -->
{"kind":"out","name":"supergit.mint.ref","op":"supergit.mint","outside":["host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:23","type":"key@revision"}
<!-- end book:42b984e28d7ab60b8679 -->
<!-- begin book:b69c83c9ef2f1eaaef14@8bf6c21daa4af3415ea9b1a71f0ad4de56e07e9fccab4714b27fa8e10798ce51 -->
{"does":"Index design, spec and Python symbols as keyed nodes for one epoch.","kind":"op","name":"supergit.scan","patron":"Supergit","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141"}
<!-- end book:b69c83c9ef2f1eaaef14 -->
<!-- begin book:b4282e0f4f783219d2a8@75d8dd9ddfa2abf2f4e2c6b98b43a34fb80c8dfe64f6f72d733952eef522999c -->
{"kind":"in","name":"supergit.scan.inputs","op":"supergit.scan","outside":["owner","host"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141","type":"design, spec and source files, with a parent snapshot"}
<!-- end book:b4282e0f4f783219d2a8 -->
<!-- begin book:5e20975e3ad79c2f9115@4a19c5b03e79e5d27c9d5739de38af45188f9cfbcde9c112468ea84fcd590cce -->
{"kind":"out","name":"supergit.scan.epoch","op":"supergit.scan","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141","type":"snapshot of nodes with up and down links"}
<!-- end book:5e20975e3ad79c2f9115 -->
<!-- begin book:7720eeb68dd2482d5040@36013fcd9e019897a3f9a8c44ab6a53d8c57becc531c10c7de6a59d858f175dc -->
{"does":"Follow links up or down from one node in a snapshot.","kind":"op","name":"supergit.trace","patron":"Supergit","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141"}
<!-- end book:7720eeb68dd2482d5040 -->
<!-- begin book:d08386cdb9bd82f04c8c@4ae4ca4d63f6cfca10f742addd7b9d9ebc0a5c395ce7ddb7c425e8f717634288 -->
{"kind":"in","name":"supergit.trace.epoch","op":"supergit.trace","src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141","type":"snapshot"}
<!-- end book:d08386cdb9bd82f04c8c -->
<!-- begin book:0b0ab5e23e0f98004f59@f1c3a65d24bc3fc4ab8632f4fe4f1d44291f0d43f6f5c9a3f48e27b904a07fc6 -->
{"kind":"out","name":"supergit.trace.nodes","op":"supergit.trace","outside":["owner"],"src":"supergit@ec1e062:skills/supergit/references/doctrine.md:141","type":"the linked nodes"}
<!-- end book:0b0ab5e23e0f98004f59 -->

## Links

<!-- begin book:66687eb5dcf1d59b940b@3f1033b296422e605f918ac3d5b604f7793aad1a661788a25128eb4165971881 -->
{"from":"book:9b01837d776628bd631a@ef2e78ad6b5ae74350089520a9bb030aa79a0f399f5e933e33b4e123fb463470","kind":"edge","name":"ada.checkpoint.decision to horus.dispatch.decision","recipient":"book:f50af43fb34dbb598269@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:f8812ece2e2d0c42f3b1@d62acdedc5eb786bdae33627e4a384fff7d9700d2f587f80abfc432a80323e28"}
<!-- end book:66687eb5dcf1d59b940b -->
<!-- begin book:a1209afc10995a08f1cc@7a71e653ee61c312f550b9d1cedd681c9815f41b90395eaf196cdd8a943aebed -->
{"from":"book:24205ae40319f117ce90@8113a4c72b887f3b0072438c1c96050f7df53a1009f731029758c2da98e960d9","kind":"edge","name":"ariadne.audit.ruling to horus.audit_ruling.record","recipient":"book:cb5fc96d25766fe420d9@aa8e22a35032c797ae6df0de433c4f570923f501792958e673332f6b711d3c73","to":"book:c3a191f1ab96f0b5132b@c326a9dda6eaac98d4ac01c2d73fa2b043d178084e5ed960a1b45b1c438b047d"}
<!-- end book:a1209afc10995a08f1cc -->
<!-- begin book:b21c1cbb84005e012a34@f1f99937d7ccd9ca1c8cefa36fe3e9f24a0c93844bde8e8990fa945e5cb686ce -->
{"from":"book:24205ae40319f117ce90@8113a4c72b887f3b0072438c1c96050f7df53a1009f731029758c2da98e960d9","kind":"edge","name":"ariadne.audit.ruling to reaper.inquire.ruling","recipient":"book:f14350de4c635f87d22e@232a8fba115719959a6c04f4f5b1cc9c4f86f56396023cee6453c503373fc12f","to":"book:bd09f4afa2a57671890a@b31d900e0dceb825aceaf7575dc6efa2d8b9021de0f5178d163bee8637794f28"}
<!-- end book:b21c1cbb84005e012a34 -->
<!-- begin book:153d1e448bb4f4a17eac@37dcf32cf6f8c0300574a76590f73b967b104a49f8022b6c71f29583990ce094 -->
{"from":"book:e3d79ebe4bd4f90b0ae3@defc3d81f4a940d7c6232a2b813156b757d8735e854fa632176cbfe0d61f1ef7","kind":"edge","name":"canary.observe.matrix to ada.checkpoint.evidence","recipient":"book:7b9d743a4b6528ba6ccd@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd","to":"book:706c4e90bbe55d795628@3b69b3136674bfcd706b1d12f853e18b7c0fe76c2b02eadd34aeae297034ac8e"}
<!-- end book:153d1e448bb4f4a17eac -->
<!-- begin book:62937d9436ac97d10225@c281f663c676c44a7dd42092504050d0cb4d9363619ab9ee69b20a7f039d1a73 -->
{"from":"book:e3d79ebe4bd4f90b0ae3@defc3d81f4a940d7c6232a2b813156b757d8735e854fa632176cbfe0d61f1ef7","kind":"edge","name":"canary.observe.matrix to reaper.inquire.matrix","recipient":"book:f14350de4c635f87d22e@232a8fba115719959a6c04f4f5b1cc9c4f86f56396023cee6453c503373fc12f","to":"book:1134180bd1eb8255fc78@91b223fab8ef17c45a36eb26f7cbcd26c0f5f6cf88bf6a833e7aead94df4af12"}
<!-- end book:62937d9436ac97d10225 -->
<!-- begin book:aab7dcf8cb85cdb8eb6c@d6b2d1986e61b67fd33fc2dd6f3e18b59cb7be122d511ad8a653a2cdb64bad88 -->
{"from":"book:898a181fc4d2c8df8bd7@12b860b77f89ea868db7fb94de41ad80e6172a68467c5056a61c5369725ceec2","kind":"edge","name":"chiron.install.universe to horus.dispatch.universe","recipient":"book:f50af43fb34dbb598269@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:cd022c59c2cbc374a1fd@4a3aefc1057d6141dfa5580fc44abae08a766e7d62de19f4ab976ecfea8ad719"}
<!-- end book:aab7dcf8cb85cdb8eb6c -->
<!-- begin book:0c92d30bf4ab161d83df@5c4bd9db11cc7c104fe8ed4faa06400a497ec7c09bf00de9e6567b39445355c4 -->
{"from":"book:967e6b51a5a1d4c92743@7a316a71a936c13345049361b98b5bd71a399fd3b6465dfdb1732879781b27eb","kind":"edge","name":"hecate.enumerate.case_list to megistus.testgen.case_list","recipient":"book:8697fc240dc77076d070@1030075674b41aa1735af5fddef400d2bb98a661701678340c9c36e4a1551a2b","to":"book:f6fc5af80b8c5b8fc452@45eca84b02970624f5f563c5783ab9788d97bab483f365c0236cf51a1dbb1f65"}
<!-- end book:0c92d30bf4ab161d83df -->
<!-- begin book:822c1dbc5c442c9c3430@4bca8576c89bd3b301bb0e7e875f1d1367602ebaae08e1220bc03cc67fc576b5 -->
{"from":"book:b0329ae75e97c97b11a9@f62b9f68d1c40659286bd23277ecf30b216fb5d99abdafcc1819a06802b0a43a","kind":"edge","name":"horus.audit_ruling.allowed to horus.heal.ruling","recipient":"book:18e434840fa8b3fa0034@8201812ed7621205434acff7a616b0ed8045e7245b86dd8367c2c663e4126cdb","to":"book:e59440c212ea1f58e746@3ce06f82116d0d89746672d473471f2a4826dfcaffac287bc793753b7503dcae"}
<!-- end book:822c1dbc5c442c9c3430 -->
<!-- begin book:0eaa3201cd3d93794889@3501a2f157731a05f7e9a1ebf369b498d0849f7866f0966924c1ba8c68c50a55 -->
{"from":"book:dabff26df02e241b6dfe@33ae8f7ece45efb1a57cbbedae0b52e4be0596cd509a65d5ecc7b2e9fde60e4b","kind":"edge","name":"horus.dispatch.frame to ada.checkpoint.instruction","recipient":"book:7b9d743a4b6528ba6ccd@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd","to":"book:b00559162a7346b53284@fba564f2815ce1f8300169969b680dcc9a3d5de97cc430e326893354a135d4c6"}
<!-- end book:0eaa3201cd3d93794889 -->
<!-- begin book:ac9af11283ecfc906d44@19981eae59ad71abea390a18a9554926ea79a1a78b9a67595058b996ab461e1e -->
{"from":"book:dabff26df02e241b6dfe@33ae8f7ece45efb1a57cbbedae0b52e4be0596cd509a65d5ecc7b2e9fde60e4b","kind":"edge","name":"horus.dispatch.frame to canary.observe.placement","recipient":"book:5aa52e61fa2bcd31358b@3dce8f6ec17fe32ab6112187cf2accb479e88edf72e1ca50965bc86d9dbc5c8d","to":"book:983ba79b09f50ba71d2b@913e74a17641743e783fcbdb2ec2c9568ba5614f89c1457f614083643d52b682"}
<!-- end book:ac9af11283ecfc906d44 -->
<!-- begin book:e90c5c0c20acde9aa3f9@934d61a7d13c1a281cb2aa925397548af60faa516cc0e919472990533dd58b9b -->
{"from":"book:617a1b96c75d29fc4f29@9e75e48a338e7f2227402802fe877e2c54a070d5b26e4fae66a5cb6715adfa8f","kind":"edge","name":"horus.heal.revision to horus.dispatch.rail","recipient":"book:f50af43fb34dbb598269@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:c0bf51404600e531d293@4bfbaf5b22a2a3bc9e44bda6f8c0c89f93512cc9c0f1c2f33c19081e802ef405"}
<!-- end book:e90c5c0c20acde9aa3f9 -->
<!-- begin book:f599bb1f46793f7362d7@7a3f33dc47af98f0e13e7dbae269a9bd4d222b90fd99066fd828c95fd43f766f -->
{"from":"book:1697cdd87b34604155e0@c647368b0efbfcbb9db8643a53f006d03679e4c5861cfb89b1c68c1346b76949","kind":"edge","name":"horus.run_suite.canaries to ariadne.audit.canaries","recipient":"book:68d605f8d7796c3ffe7b@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0","to":"book:34d2b98a6bf809226e80@24a70ca959ae2df9a4535c2f3721db5e36d147aef6c2957b5552f7a0ceefaf0c"}
<!-- end book:f599bb1f46793f7362d7 -->
<!-- begin book:545c144792293beae8e8@77d8985601ea85e2b87904f984815f9b1b3af9bc4d54c7c9edc53ada0fa03ea8 -->
{"from":"book:11415ec2de80a83d87ea@499e296bff1d672d74174c17c1871f0f8cef9760df78c7cd137da6d68f615ecf","kind":"edge","name":"horus.run_suite.red to horus.spot_heal.red","recipient":"book:a04baa6d097c8a3cc554@bc9020dd6295b790ef97ca567fdca63f81ca41dc3a4ab55a2a313347c5c96c0a","to":"book:7712a2923bc1a4a4ce1f@b661e82df56f2c0df0e48b5a24ae005b7cb9584aea42473c93e929bf4520b534"}
<!-- end book:545c144792293beae8e8 -->
<!-- begin book:892687d61de4871981b5@61eb5dc6c40d1bcc3061c2f1dfd75ed4a3074a77c02ccebf3137e14e7e233898 -->
{"from":"book:0565cc92dd430da00782@4ce045525f681bc874f35b029ebb6657bf8263d6a86af1c55337af232712ce92","kind":"edge","name":"horus.run_suite.report to ariadne.audit.report","recipient":"book:68d605f8d7796c3ffe7b@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0","to":"book:0ed140b5fe3ffb3bb0d5@895cad8d03e07bd6e180c4480ff46b2ef47d8e4e3639c23d9160a01d457658b4"}
<!-- end book:892687d61de4871981b5 -->
<!-- begin book:692a92472aa4be608d3a@2a477fb1e6d842ce02976e21f15b97abecc2383c49cff61f81f09c99435332d0 -->
{"from":"book:5dd16260e98cccc7221d@1e934d85ad80879ce3d37a62e7e3a089f04b612e7777dbe9554d10ec4846e7e4","kind":"edge","name":"horus.spot_heal.patched to horus.run_suite.source","recipient":"book:588241d329b0bc460ee0@6d6ae73aa6ae6067240ef2479f77fef07e491574ef3429970521061feddf7ac7","to":"book:1a81c2c3fde26777ebce@f47125a7b4857d0d0380e4f93098abbf40e6f2854848ab6ac77f2924a8221a6f"}
<!-- end book:692a92472aa4be608d3a -->
<!-- begin book:73c4be4604086330a470@cfb9565d5f342b68fcf03a8d36058a91a9cb9309d2c4c12121803eaa52ab4b4d -->
{"from":"book:ba7bd2f56922fbc40cb2@fdbf7e8f8628b9d1c51884b9c5842b90d3628cdbeeb733b9ca7a378d784a7cf1","kind":"edge","name":"horus.spot_heal.status to ariadne.audit.report","recipient":"book:68d605f8d7796c3ffe7b@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0","to":"book:0ed140b5fe3ffb3bb0d5@895cad8d03e07bd6e180c4480ff46b2ef47d8e4e3639c23d9160a01d457658b4"}
<!-- end book:73c4be4604086330a470 -->
<!-- begin book:0646443031dc6f9927c2@38e057514eb878f64a22f06d0275ba14fb983091bf134bdf6efe04e81b99e924 -->
{"from":"book:e8acdecea890beb5c670@6d4081f824afea2e0ae4c5cd07474b00f6683b01b28bdadf3f78c893cdc06c3d","kind":"edge","name":"jacquard.rubric.rows to ada.checkpoint.evidence","recipient":"book:7b9d743a4b6528ba6ccd@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd","to":"book:706c4e90bbe55d795628@3b69b3136674bfcd706b1d12f853e18b7c0fe76c2b02eadd34aeae297034ac8e"}
<!-- end book:0646443031dc6f9927c2 -->
<!-- begin book:abfd551ed5025e0c5d6e@83c446836dea526212a2cc58f14ade93e4c96a955b430746ec66661bb220d258 -->
{"from":"book:e8acdecea890beb5c670@6d4081f824afea2e0ae4c5cd07474b00f6683b01b28bdadf3f78c893cdc06c3d","kind":"edge","name":"jacquard.rubric.rows to megistus.judge.claim","recipient":"book:1bcd58729e26735c6a5b@7a55978cfd0cc9f69577dbe42cfc94e8549d786bd2ca19dbfcdd9933808f792c","to":"book:967c1efb53da38762a1d@0ade26d2d45452c271c92fad1b2ce207424c0cce887c7f4c732f01a6432b76c3"}
<!-- end book:abfd551ed5025e0c5d6e -->
<!-- begin book:bcc16746004acebacc2f@ece1475052934475887900862ee024790d65a8e3f88eeeb53c9c411afb0c5b4e -->
{"from":"book:680de1a776c86fe8a015@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to ariadne.audit.spec","recipient":"book:68d605f8d7796c3ffe7b@1c30ecdd8a11dffefc0e544c53f2ae29936fd92a2795c6e0fceb97283f442ff0","to":"book:e6142d936da231497172@09661cb323bfd6f04f2a9009a56c03d4ae64f8e84ee06bdbd6292729d39ceeaa"}
<!-- end book:bcc16746004acebacc2f -->
<!-- begin book:c50745db2a50a694e650@30202167d82ff56d5159c4096759f8bdb24887726356fab89c9eec851364f619 -->
{"from":"book:680de1a776c86fe8a015@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to hecate.enumerate.slice","recipient":"book:90fa1d8068984cc81097@ac2689845cf7d09b613731946a15731f37e7fcf9baf624bf34792be71b603a16","to":"book:1dff2e5be18b1077ff13@6ed9e2368412b1c92973520691d07c2f3ba956a79eb773c5c5b7d88f667e6ca2"}
<!-- end book:c50745db2a50a694e650 -->
<!-- begin book:484402524d3c5ca25bc3@842c53f90679f99a2b5604410bad2d058e0eb7514e38a765e617532f43abf90b -->
{"from":"book:680de1a776c86fe8a015@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to horus.dispatch.packets","recipient":"book:f50af43fb34dbb598269@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:5280f2c957c140792e66@d258053645935a17711d520e76efbbf9f40515782c8ca91114aab647a8f71dce"}
<!-- end book:484402524d3c5ca25bc3 -->
<!-- begin book:8d3d1ca7f2cd8db00cef@f7adb72bb9bac68e5f303a694df8f09c6c2b86ad60b708247cd7d26fd67c0fee -->
{"from":"book:680de1a776c86fe8a015@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to megistus.lower.slice","recipient":"book:9aa9db20a0921e052af1@7724f1fc266bccc9578fa958e81f0ab6e6f4a65db9ae56bd66f98af075ff4af4","to":"book:f3ddb22bcbf16f9390a8@1be98eb93ea83f0a5c8accdfad5699c8f670a1807bc2ff18f753a647a4bd0359"}
<!-- end book:8d3d1ca7f2cd8db00cef -->
<!-- begin book:7c403f0b21fd86299c14@fb2184a24b7eb7325ded7b68db8fa2ddd0cbbbba220b7b5ac053e05627d6bf01 -->
{"from":"book:680de1a776c86fe8a015@64f755d884dc2b111e752358ff017f66c809157c1aa16636db429aebf93d6f64","kind":"edge","name":"legis.admit.slice to megistus.testgen.slice","recipient":"book:8697fc240dc77076d070@1030075674b41aa1735af5fddef400d2bb98a661701678340c9c36e4a1551a2b","to":"book:b6bdd3ab4976a85ea9a0@de3dd3e7e112628afbd2e79fcb5dcd71a4ebb53c988e9014cc1b8f420003bd2a"}
<!-- end book:7c403f0b21fd86299c14 -->
<!-- begin book:a7e07338cf55c82f4344@fb379eccc42fc54de892a14b567532693e75e9f37fffe906d61525d7bb4a7333 -->
{"from":"book:862ea79998843fd6670c@ad1a104afd7a41f8289959694e851a406401fea4f569c7bad1a02404d2957cdb","kind":"edge","name":"legis.compile.rail to horus.dispatch.rail","recipient":"book:f50af43fb34dbb598269@9fce34137409dcb3e196b9c881bceb729578b01e4863d9d7a4a5fd1ab8ff339b","to":"book:c0bf51404600e531d293@4bfbaf5b22a2a3bc9e44bda6f8c0c89f93512cc9c0f1c2f33c19081e802ef405"}
<!-- end book:a7e07338cf55c82f4344 -->
<!-- begin book:0667e46b11c23539c4a0@24cc5183d4b1d9059295476f2cf1454e535df509ea888f0acf318a46775ce090 -->
{"from":"book:d38cb34f3f44431fc325@0b20c5693a9d0dcd974897dc52aee6cdffed2fc104871b835ef9eebf8eb6fed8","kind":"edge","name":"megistus.down.correction to megistus.up.claim","recipient":"book:5aabac24623172b52359@622e0401372b6d572228c990b26f0bfcae895c4a13c1976cd4394f2b8c3fa5eb","to":"book:0009f5d0a35a07002891@94b35c95a14edcea19395ec6b7fc45f2724144c86117fe69afbdac97440297ce"}
<!-- end book:0667e46b11c23539c4a0 -->
<!-- begin book:1e335289817cf683033b@8c5de5e6aef91c500081816aaf235997687a6866826f67206bd9a6ded0a0ab23 -->
{"from":"book:12369d356d966e2beae9@628c0773880571a2a2ae153fecce7d668b5eb7765383a4f78c56f70a21de7418","kind":"edge","name":"megistus.judge.notes to megistus.repair.failure","recipient":"book:0f18da08de240c42f1a1@5b02adc8df7e8a11d83bff2b1c495f9fe49c38d47c54c7f7ab35d146102432e1","to":"book:22236445928bb9b8dd52@69d2d8f4ff7b11d6e70a17302817c7b6648b16198bd9626e8cc47a929c641e54"}
<!-- end book:1e335289817cf683033b -->
<!-- begin book:09514cfe0c55c23c2906@b1894e3967645d42c32ace4790a4c34e11ab2b8ed71ee971662c574d9f8f881d -->
{"from":"book:940a3337b77266ebb4c5@cd39bc26db990294a46ca2b63a9d93e10c4a42769d2e7d27e9bc6a280edef3f0","kind":"edge","name":"megistus.lower.code to horus.run_suite.source","recipient":"book:588241d329b0bc460ee0@6d6ae73aa6ae6067240ef2479f77fef07e491574ef3429970521061feddf7ac7","to":"book:1a81c2c3fde26777ebce@f47125a7b4857d0d0380e4f93098abbf40e6f2854848ab6ac77f2924a8221a6f"}
<!-- end book:09514cfe0c55c23c2906 -->
<!-- begin book:c5390ed01913a64d4ae5@d35537d85a7562d55bae7cd88b6998a599b66e7c21f5965930791100bddd0fa7 -->
{"from":"book:940a3337b77266ebb4c5@cd39bc26db990294a46ca2b63a9d93e10c4a42769d2e7d27e9bc6a280edef3f0","kind":"edge","name":"megistus.lower.code to megistus.judge.claim","recipient":"book:1bcd58729e26735c6a5b@7a55978cfd0cc9f69577dbe42cfc94e8549d786bd2ca19dbfcdd9933808f792c","to":"book:967c1efb53da38762a1d@0ade26d2d45452c271c92fad1b2ce207424c0cce887c7f4c732f01a6432b76c3"}
<!-- end book:c5390ed01913a64d4ae5 -->
<!-- begin book:f30050f208cda688bb32@80357c8942896e2819153c84f2c19c4b21c29419e40c0be78d9340715b333d7f -->
{"from":"book:940a3337b77266ebb4c5@cd39bc26db990294a46ca2b63a9d93e10c4a42769d2e7d27e9bc6a280edef3f0","kind":"edge","name":"megistus.lower.code to megistus.up.claim","recipient":"book:5aabac24623172b52359@622e0401372b6d572228c990b26f0bfcae895c4a13c1976cd4394f2b8c3fa5eb","to":"book:0009f5d0a35a07002891@94b35c95a14edcea19395ec6b7fc45f2724144c86117fe69afbdac97440297ce"}
<!-- end book:f30050f208cda688bb32 -->
<!-- begin book:c668ec405f62e8f8cd55@d6ddb7c12de72277a1bdf80366b80cfc1676869e2695cc868917671299851c9a -->
{"from":"book:c817bd4adb1184342003@1a571ba85121bf30adf66d07694932273940db6cc2d57258e4ba4a0d87651a96","kind":"edge","name":"megistus.repair.changed to megistus.judge.claim","recipient":"book:1bcd58729e26735c6a5b@7a55978cfd0cc9f69577dbe42cfc94e8549d786bd2ca19dbfcdd9933808f792c","to":"book:967c1efb53da38762a1d@0ade26d2d45452c271c92fad1b2ce207424c0cce887c7f4c732f01a6432b76c3"}
<!-- end book:c668ec405f62e8f8cd55 -->
<!-- begin book:9c92903b1ce1c58c9619@6b8b35725aef57ba96928b1912a1ffc14ac5d82b2e1095cdeb5b5054586c2886 -->
{"from":"book:9d2fcfbca91fa13f0ccb@12cfa7ab56e44cf53c9edc5c480be04d52b004d1cf3fe5b6e22d99428a1c58a1","kind":"edge","name":"megistus.testgen.tests to horus.run_suite.tests","recipient":"book:588241d329b0bc460ee0@6d6ae73aa6ae6067240ef2479f77fef07e491574ef3429970521061feddf7ac7","to":"book:352f4b4dea97eeeb05a4@d1b7a62ea560c0feaa38d164ddea822c908927f6044468d6e8443bf59371dcaa"}
<!-- end book:9c92903b1ce1c58c9619 -->
<!-- begin book:fdbc2c6d69a9351a38da@ee44cc544e43ef76d3d968ec71c57f25fe6e06d78cb1d1e938a9e65cb32f33cd -->
{"from":"book:9d2fcfbca91fa13f0ccb@12cfa7ab56e44cf53c9edc5c480be04d52b004d1cf3fe5b6e22d99428a1c58a1","kind":"edge","name":"megistus.testgen.tests to megistus.lower.tests","recipient":"book:9aa9db20a0921e052af1@7724f1fc266bccc9578fa958e81f0ab6e6f4a65db9ae56bd66f98af075ff4af4","to":"book:1334d7dfecb42eb82ede@18a53261477b4985bd0e995a82d05add49dd7e6776c5c55274cb7242b77241a8"}
<!-- end book:fdbc2c6d69a9351a38da -->
<!-- begin book:e39ff38600a9d5f40ad5@606c41e1f0583d5de40182490a131b858e7c239f1e3a8138ca659f5cb5f20eb1 -->
{"from":"book:006c8473ecaa36f68c17@f1e17fb1708a0d564eb3ecd1944635b09ee7efb4ca9c34ee7bbb185262dd1031","kind":"edge","name":"megistus.up.counterexample to megistus.down.counterexample","recipient":"book:eb6a3b62cdbc79b3dcc0@8af97e9ff6ec111681fe4b585dca15a989d77cd26a1a4aa23db57817716f3b07","to":"book:bfe7028cb8a719c3a427@8de9e845f7c7f96bc8f996a1b0968b3fa04fe44e8b4e0c5d5f396949e4e368a4"}
<!-- end book:e39ff38600a9d5f40ad5 -->
<!-- begin book:c5f501c6964e0c4d85d8@a7cb17f28ac4d6f2f1a57fa15fd239bef07e3d09342450fc8a98bec72a9d0da0 -->
{"from":"book:278bad2183e13a12fb32@8924a1aba43e2fe4a319f5ef915c339ca1c85ca31a74ada7e3d9d21e44ffb7a2","kind":"edge","name":"reaper.inquire.finding to ada.checkpoint.evidence","recipient":"book:7b9d743a4b6528ba6ccd@9cf6310eada8be65547d8fb7183e8f6efc6391828374ea7bbb8613396279e7cd","to":"book:706c4e90bbe55d795628@3b69b3136674bfcd706b1d12f853e18b7c0fe76c2b02eadd34aeae297034ac8e"}
<!-- end book:c5f501c6964e0c4d85d8 -->
<!-- begin book:d81b75baf4e7ac2d8810@063f0d233f69b6a33b5b86e3c00d877fcf98da7bc6f33d4b8d6afe7dea1c234e -->
{"from":"book:278bad2183e13a12fb32@8924a1aba43e2fe4a319f5ef915c339ca1c85ca31a74ada7e3d9d21e44ffb7a2","kind":"edge","name":"reaper.inquire.finding to horus.heal.finding","recipient":"book:18e434840fa8b3fa0034@8201812ed7621205434acff7a616b0ed8045e7245b86dd8367c2c663e4126cdb","to":"book:cef1e5bcd7327c3104c0@a4f2252c00dd45904cc3277a7ca4a93b559fbba99b6815d7beddeb6b7bf3e077"}
<!-- end book:d81b75baf4e7ac2d8810 -->
<!-- begin book:88255caa8ed80ce79076@714a268c4158f00ee4efc614ceddbd269e0b0d95b9c3802ebe956375686934d3 -->
{"from":"book:5e20975e3ad79c2f9115@4a19c5b03e79e5d27c9d5739de38af45188f9cfbcde9c112468ea84fcd590cce","kind":"edge","name":"supergit.scan.epoch to supergit.trace.epoch","recipient":"book:7720eeb68dd2482d5040@36013fcd9e019897a3f9a8c44ab6a53d8c57becc531c10c7de6a59d858f175dc","to":"book:d08386cdb9bd82f04c8c@4ae4ca4d63f6cfca10f742addd7b9d9ebc0a5c395ce7ddb7c425e8f717634288"}
<!-- end book:88255caa8ed80ce79076 -->

## Positions

<!-- begin book:670c5449be40d1d6aa88@58c99e28d03ee368b00ac9ca1bf9688cc9a75af02aaa872e5c8c8d323a3934f5 -->
{"kind":"position","name":"chiron.install","output":"universe","recipient":"chiron-constellation","runs":"chiron.install","src":"legis@4b6ac84:skills/legis/references/Legis.json:5"}
<!-- end book:670c5449be40d1d6aa88 -->
<!-- begin book:854e3e11b8db04178108@425de3f68e61e637b094c2693f73023614eff52025cdb766ba0ce3c616a665cb -->
{"kind":"position","name":"horus.admit","output":"commission","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:9"}
<!-- end book:854e3e11b8db04178108 -->
<!-- begin book:72d7f846b9e39e7e7124@212932eeac7ee14c3945ff5501008ad90fcafa32371373f7fb14f593dd0d6727 -->
{"kind":"position","name":"horus.epochs","output":"epoch","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:13"}
<!-- end book:72d7f846b9e39e7e7124 -->
<!-- begin book:3d11afe436950769d94f@714df13d9dcae364f6aa08a1551d9b31f48cd0dc05f5975566b92576bb4a4629 -->
{"kind":"position","name":"hecate.enumerate","output":"case_list","recipient":"triple-hecate","runs":"hecate.enumerate","src":"legis@4b6ac84:skills/legis/references/Legis.json:17"}
<!-- end book:3d11afe436950769d94f -->
<!-- begin book:740fe428cb473d1b7c79@b6f1ceb1296faf7fd6bd69f46a09c24d64d5f70036c4e602317223594904c5f6 -->
{"kind":"position","name":"megistus.testgen","output":"test_candidate","recipient":"trismegistus","runs":"megistus.testgen","src":"legis@4b6ac84:skills/legis/references/Legis.json:21"}
<!-- end book:740fe428cb473d1b7c79 -->
<!-- begin book:02692ab6c403cb1385c6@c5627fd77855d1af02fa2b5ccd30636cb4552e7636275bf60ccfef56f0a791df -->
{"kind":"position","name":"megistus.test_gate","output":"frozen_tests","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:25"}
<!-- end book:02692ab6c403cb1385c6 -->
<!-- begin book:2a88d4f94c630289b994@d10fa27fc52aaac3a03ee54bd87c794527443e24d299389f38a0456d2a9aebeb -->
{"kind":"position","name":"megistus.plan","output":"qualified_plan","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:29"}
<!-- end book:2a88d4f94c630289b994 -->
<!-- begin book:37311c2e5ed4402c0872@d280541564230481058152754118d6d1c5c136f8b6f1244b2f41a341efc40f8e -->
{"kind":"position","name":"megistus.code","output":"candidate_code","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:33"}
<!-- end book:37311c2e5ed4402c0872 -->
<!-- begin book:5013472f534476477f61@9e934a6cb898a0e9daf0472e327633149842787bc6e0f206674da163c7e0b7f1 -->
{"kind":"position","name":"horus.run_suite","output":"suite_run","recipient":"bound runner","runs":"horus.run_suite","script":"run_suite.py","src":"legis@4b6ac84:skills/legis/references/Legis.json:37"}
<!-- end book:5013472f534476477f61 -->
<!-- begin book:eed3d4a0e013d960d8f6@92daa73ea065b1a0497374b35308f6d7829cb6f49207454dfaa90772b7433746 -->
{"kind":"position","name":"horus.epoch_join","output":"epoch_candidate","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:42"}
<!-- end book:eed3d4a0e013d960d8f6 -->
<!-- begin book:238987644c941e6f4763@5ed7a75910653cdac8816ce7d1f2ccb99444b3ea07f9cb3cf9aa998d44353df9 -->
{"kind":"position","name":"horus.epoch_qualify","output":"epoch_delivery","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:46"}
<!-- end book:238987644c941e6f4763 -->
<!-- begin book:7c5ffed559bdc450381f@e20426dc692b9202c86478793053c3783a54d03d9d962a21c5395e807a2e1598 -->
{"kind":"position","name":"canary.expected","output":"placement_roster","recipient":"canary","src":"legis@4b6ac84:skills/legis/references/Legis.json:50"}
<!-- end book:7c5ffed559bdc450381f -->
<!-- begin book:78d7d92f6696c78f6aa9@d84f0eb563e22d98565994ce832b34e07b0667ae65fc09fcba46a012fdbeada0 -->
{"kind":"position","name":"canary.actual","output":"read_receipt","recipient":"canary","runs":"canary.observe","src":"legis@4b6ac84:skills/legis/references/Legis.json:54"}
<!-- end book:78d7d92f6696c78f6aa9 -->
<!-- begin book:1c4a3cb6d53d6b86c270@dd866b540dfcd7a118224a4554e18fb0240f2d4c53fc670a8fed90b378b054e7 -->
{"kind":"position","name":"canary.settle","output":"matrix","recipient":"canary","src":"legis@4b6ac84:skills/legis/references/Legis.json:58"}
<!-- end book:1c4a3cb6d53d6b86c270 -->
<!-- begin book:1108183dcae291dd83b8@fe79c1ff62f332c326faccd4cdb0e0a818e04582077290a9fda8c1aadd495ccd -->
{"kind":"position","name":"ada.checkpoint","output":"continuation_decision","recipient":"lovelace","runs":"ada.checkpoint","src":"legis@4b6ac84:skills/legis/references/Legis.json:62"}
<!-- end book:1108183dcae291dd83b8 -->
<!-- begin book:43879feaa68717f73090@b58371e3f6022e1e3efe720845d7021c640691d8262197587e5221a3f96f7352 -->
{"kind":"position","name":"janus.compare","output":"rival_ruling","recipient":"janus","runs":"janus.compare","src":"legis@4b6ac84:skills/legis/references/Legis.json:66"}
<!-- end book:43879feaa68717f73090 -->
<!-- begin book:18401891ad6da5f93729@e09ce425c014da33adb296b4e5e244f7c3d75568a5318937401cbe4fe0f68113 -->
{"kind":"position","name":"reaper.inquire","output":"finding","recipient":"reaper","runs":"reaper.inquire","src":"legis@4b6ac84:skills/legis/references/Legis.json:70"}
<!-- end book:18401891ad6da5f93729 -->
<!-- begin book:349aa770d361752c2054@b34d84807bf8aa71940fb4b8775350c63a8e35d83f98bc9f7b3af375df858567 -->
{"kind":"position","name":"horus.flash","output":"changed_premise","recipient":"horus","runs":"horus.heal","script":"spot_heal.py","src":"legis@4b6ac84:skills/legis/references/Legis.json:74"}
<!-- end book:349aa770d361752c2054 -->
<!-- begin book:509c4bdf2986db61ccae@1c10f56af92d29d3643015d9544823b593c3cac37cd33085efad9aea04f10f74 -->
{"kind":"position","name":"horus.reopen","output":"resume_frame","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:79"}
<!-- end book:509c4bdf2986db61ccae -->
<!-- begin book:c7279679d8efc3badb4c@9d6af56380df5f15120a8ac5ab662f261d02460bed07dac2a85249971afa56ff -->
{"kind":"position","name":"horus.defer","output":"saved_continuation","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:83"}
<!-- end book:c7279679d8efc3badb4c -->
<!-- begin book:1a2b53929c3f4783d58b@fe330c2e1a4e56253a32c92a9ccea48f3d5801eec8dadd31564d72dc27b47c1b -->
{"kind":"position","name":"horus.resume","output":"resume_frame","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:87"}
<!-- end book:1a2b53929c3f4783d58b -->
<!-- begin book:1acbd5093a13ced9e09b@e1aed7875edd952dd3d1c4acf0fa72ada55057127c06ed47d336e2bf402d8698 -->
{"kind":"position","name":"horus.root_join","output":"root_qualified","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:91"}
<!-- end book:1acbd5093a13ced9e09b -->
<!-- begin book:459f2b66484903b472a1@c53687ad202e67b9ba2793c91f944b466d439d1c49ada69650bf5e291cb19c65 -->
{"kind":"position","name":"horus.reduce","output":"release_snapshot","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:95"}
<!-- end book:459f2b66484903b472a1 -->
<!-- begin book:654830a1bac87321af4a@841dcfc3692140cc282c7f10eb5b1363abd06bc1da7141e6e3fa994d505bd45a -->
{"kind":"position","name":"horus.deliver","output":"artifact","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:99"}
<!-- end book:654830a1bac87321af4a -->
<!-- begin book:1c78bb91289a549d1f5a@b61853f8c5757c04609b2312043ff95915c52d2a6dbf190fa2068b398bb1b4bf -->
{"kind":"position","name":"horus.reproduce","output":"descendant_artifact","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:103"}
<!-- end book:1c78bb91289a549d1f5a -->
<!-- begin book:2d760e6680606d81d6a6@244fe80685cbe46abede511488246201d980eacbbe8621db262f0c182979e409 -->
{"kind":"position","name":"horus.settle","output":"settled_cut","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:107"}
<!-- end book:2d760e6680606d81d6a6 -->
<!-- begin book:c4a3e7a7294c9a1fa275@9c994576b39b133230ab884cd125370d190b8646b9373f1d78894effdf905692 -->
{"kind":"position","name":"horus.partial","output":"artifact","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:111"}
<!-- end book:c4a3e7a7294c9a1fa275 -->
<!-- begin book:0678c38c1378ff12015a@49a7e4e9addd2f616a2efd3322f7f2a0a96c6d8195b29ecdc9c7f6cd338b6dcb -->
{"kind":"position","name":"horus.port_contract","output":"expected_ports","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:115"}
<!-- end book:0678c38c1378ff12015a -->
<!-- begin book:ce0af4351fef2b9a5719@e101960260cb0bd6ede5cc8dd45be548d73c92d97b0eeed2ceffc2424405ba27 -->
{"kind":"position","name":"megistus.root_integration_testgen","output":"integration_tests","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:119"}
<!-- end book:ce0af4351fef2b9a5719 -->
<!-- begin book:13ad0ef72ac7accddff5@26a62baac5ea8e51847cad3a5903a620b04431a6bda552f47c04f521af87b0ba -->
{"kind":"position","name":"horus.swarm_dispatch","output":"epoch_dispatch","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:123"}
<!-- end book:13ad0ef72ac7accddff5 -->
<!-- begin book:932f7622d6a12d8a00df@6c8d3ad52398639c0a7bcfcb3cc61f9689a6dbf5e9a6bdeab154254e66bb3288 -->
{"kind":"position","name":"horus.swarm_collect","output":"swarm_deliveries","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:127"}
<!-- end book:932f7622d6a12d8a00df -->
<!-- begin book:48515811c7d85163abd0@2cb6a07839d7330cf568d7e50dbb9ed2c436434fe7a4e7473cd94902af5c8cb4 -->
{"kind":"position","name":"horus.wire","output":"wired_candidate","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:131"}
<!-- end book:48515811c7d85163abd0 -->
<!-- begin book:f696fee51f677b32e3b6@29a9a86edaaab87954af52b7217d03b0d55852fb19a82d357015e05bc71379b2 -->
{"kind":"position","name":"megistus.wire_gate","output":"qualified_wiring","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:135"}
<!-- end book:f696fee51f677b32e3b6 -->
<!-- begin book:41834040474b4303c4c7@ae78c865d77abfe0c710f9c2b80c6e7880b4f0fa993a346eeadd946ac942d5b4 -->
{"kind":"position","name":"horus.intervene","output":"recovery_effect","recipient":"horus","src":"legis@4b6ac84:skills/legis/references/Legis.json:139"}
<!-- end book:41834040474b4303c4c7 -->
<!-- begin book:2123d5a83d909ad5665a@1b99eed28ce23bb1c3d04c3fcae92fe1b60a1a222825642ae6df4f023c022f00 -->
{"kind":"position","name":"examiner.independent","output":"examiner_report","recipient":"independent examiner","src":"legis@4b6ac84:skills/legis/references/Legis.json:143"}
<!-- end book:2123d5a83d909ad5665a -->
<!-- begin book:4d3378ffaf4d5bb0d693@75d7c0841fd3f8c65aef50669ec231f44a92867d892e9fddb0e4e9e73cd759b1 -->
{"kind":"position","name":"megistus.up","output":"counterexample_or_support","recipient":"trismegistus","runs":"megistus.up","src":"legis@4b6ac84:skills/legis/references/Legis.json:147"}
<!-- end book:4d3378ffaf4d5bb0d693 -->
<!-- begin book:e1ebb08b8e6b52742c5b@f752ded31fdd74cf1917c3754a33fe23417634cf45f891a5e8cafee39fe2bd91 -->
{"kind":"position","name":"megistus.down","output":"correction_or_confirmation","recipient":"trismegistus","runs":"megistus.down","src":"legis@4b6ac84:skills/legis/references/Legis.json:151"}
<!-- end book:e1ebb08b8e6b52742c5b -->
<!-- begin book:61df0688f4f9e7528524@69124a52231e78b5cc223ab5f18c002d7e04e8edca86a638fc9604f5a7a8d913 -->
{"kind":"position","name":"megistus.gates","output":"six_current_passes","recipient":"trismegistus","runs":"megistus.judge","src":"legis@4b6ac84:skills/legis/references/Legis.json:155"}
<!-- end book:61df0688f4f9e7528524 -->
<!-- begin book:e829013576c5669216e6@7133bcd890b99859a718ef3ea72e01871adece17d0236ea2f8c1b574a70a6961 -->
{"kind":"position","name":"megistus.lower_plan","output":"plan_candidate","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:159"}
<!-- end book:e829013576c5669216e6 -->
<!-- begin book:fac414371b4795378f65@fa0e809294f9aceddcc3392071fdc9180f753b3c4d6014e194e6d8890ade94ee -->
{"kind":"position","name":"megistus.lower_code","output":"implementation_candidate","recipient":"trismegistus","runs":"megistus.lower","src":"legis@4b6ac84:skills/legis/references/Legis.json:163"}
<!-- end book:fac414371b4795378f65 -->
<!-- begin book:8272ebf8943b2f258164@a2bd622c8adeb9783242655c706325b6e98451d7fcf550eeddb57562b09b59b9 -->
{"kind":"position","name":"megistus.trace_wire","output":"wire_trace","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:167"}
<!-- end book:8272ebf8943b2f258164 -->
<!-- begin book:0b3852f9d6ee904e563f@271b3097b53737a2e86cf616e9769b848f54afab2b22fe5c3f6fbf089a391bb7 -->
{"kind":"position","name":"megistus.root","output":"root_claim","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:171"}
<!-- end book:0b3852f9d6ee904e563f -->
<!-- begin book:45afbf5ca975ccdd5545@48caf50ec54001ed27285e018ee569fe81fcc8919b4d04962ff78c593474fc21 -->
{"kind":"position","name":"megistus.repair_premise","output":"bounded_repair","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:175"}
<!-- end book:45afbf5ca975ccdd5545 -->
<!-- begin book:e83c46b23801d6e585eb@99ce1f34303636ec0800722b264340f3f26834545e2393300bff9b85ceacf97a -->
{"kind":"position","name":"megistus.reader","output":"reader_claim","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:179"}
<!-- end book:e83c46b23801d6e585eb -->
<!-- begin book:487e55a8eb6943465954@fe34d8d944f3a80dd9db95d71cf1d8c5140d9e056eedec150c9a2ea3a065bc4b -->
{"kind":"position","name":"megistus.join","output":"join_claim","recipient":"trismegistus","src":"legis@4b6ac84:skills/legis/references/Legis.json:183"}
<!-- end book:487e55a8eb6943465954 -->
<!-- begin book:17fe1beba5b04771a59d@1c8dacbcf9675caaa5cbf322d64f28b25ad43367f1a80fa1f3394143549c9d4d -->
{"kind":"position","name":"reader.execute","output":"actual_effect","recipient":"bound reader","src":"legis@4b6ac84:skills/legis/references/Legis.json:187"}
<!-- end book:17fe1beba5b04771a59d -->
<!-- begin book:6fb9e113df72c3afae68@9b4a0bda3679994a97b8d98fa6a799a1aae926a696216390f828af90f0b926a7 -->
{"kind":"position","name":"ada.rejoin","output":"saved_return","recipient":"lovelace","src":"legis@4b6ac84:skills/legis/references/Legis.json:191"}
<!-- end book:6fb9e113df72c3afae68 -->
