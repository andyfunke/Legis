# Operators by Patron

Names and keys only. Read an entry with `book.py cut book.md KEY`.

## Chiron

Installs the constellation and checks every Patron is the pinned version before anything runs.

### chiron.install `book:e535bf3668fcd711b25b`

- in package `book:de21622bc15699bec055` from owner
- out universe `book:898a181fc4d2c8df8bd7` to horus.dispatch.universe `book:cd022c59c2cbc374a1fd`

## Supergit

Gives each piece a stable key and a content hash so it can be found, traced and checked.

### supergit.mint `book:24153d7e430e5dbb6a3f`

- in tuple `book:43e8fed94995b2265659` from host
- in payload `book:528c37c036b7b3baff30` from host
- out ref `book:42b984e28d7ab60b8679` to host

### supergit.scan `book:b69c83c9ef2f1eaaef14`

- in inputs `book:b4282e0f4f783219d2a8` from owner, host
- out epoch `book:5e20975e3ad79c2f9115` to supergit.trace.epoch `book:d08386cdb9bd82f04c8c`

### supergit.trace `book:7720eeb68dd2482d5040`

- in epoch `book:d08386cdb9bd82f04c8c` from supergit.scan.epoch `book:5e20975e3ad79c2f9115`
- out nodes `book:0b0ab5e23e0f98004f59` to owner

### supergit.complete `book:b5d37e3ca83026f38368`

- in contract `book:9d0b7f344374e73eaec0` from owner, host
- out commit `book:928546c031eafdb2cf12` to owner

## Legis

Splits the specification into slices and compiles the ordered steps. Shared scripts live here.

### legis.admit `book:be6abc6daa58c4520883`

- in spec `book:ab10d313b791f33a2976` from owner
- in cite `book:9853eda9bf987c5aaf6f` from owner
- out slice `book:680de1a776c86fe8a015` to ariadne.audit.spec `book:e6142d936da231497172`, hecate.enumerate.slice `book:1dff2e5be18b1077ff13`, horus.dispatch.packets `book:5280f2c957c140792e66`, megistus.lower.slice `book:f3ddb22bcbf16f9390a8`, megistus.testgen.slice `book:b6bdd3ab4976a85ea9a0`
- out gaps `book:2f2f72a4dabee1dd2802` to owner

### legis.compile `book:b6d835f96f4a21ba70bf`

- in manifest `book:2e38b6772ad6adee0201` from host
- in book `book:8e0ff9c954b283183f33` from owner
- out rail `book:862ea79998843fd6670c` to horus.dispatch.rail `book:c0bf51404600e531d293`

## Horus

Sends each step to a worker with only its slice, takes the result back and routes repairs to the owner.

### horus.dispatch `book:f50af43fb34dbb598269`

- in rail `book:c0bf51404600e531d293` from horus.heal.revision `book:617a1b96c75d29fc4f29`, legis.compile.rail `book:862ea79998843fd6670c`
- in universe `book:cd022c59c2cbc374a1fd` from chiron.install.universe `book:898a181fc4d2c8df8bd7`
- in packets `book:5280f2c957c140792e66` from legis.admit.slice `book:680de1a776c86fe8a015`
- in decision `book:f8812ece2e2d0c42f3b1` from ada.checkpoint.decision `book:9b01837d776628bd631a`
- out frame `book:dabff26df02e241b6dfe` to ada.checkpoint.instruction `book:b00559162a7346b53284`, canary.observe.placement `book:983ba79b09f50ba71d2b`
- out keys `book:bdfe360e83b2821eeb0e` to host
- out note `book:6f1349d5bd9fc3ab3494` to owner

### horus.heal `book:18e434840fa8b3fa0034`

- in finding `book:cef1e5bcd7327c3104c0` from reaper.inquire.finding `book:278bad2183e13a12fb32`
- in ruling `book:e59440c212ea1f58e746` from horus.audit_ruling.allowed `book:b0329ae75e97c97b11a9`
- out revision `book:617a1b96c75d29fc4f29` to horus.dispatch.rail `book:c0bf51404600e531d293`

### horus.audit_ruling `book:cb5fc96d25766fe420d9`

- in record `book:c3a191f1ab96f0b5132b` from ariadne.audit.ruling `book:24205ae40319f117ce90`
- out allowed `book:b0329ae75e97c97b11a9` to horus.heal.ruling `book:e59440c212ea1f58e746`
- out mail `book:8ec3649af03abb9829a6` to owner, host

## Ada (Lovelace)

Picks the one next move when a step settles or is held.

### ada.checkpoint `book:7b9d743a4b6528ba6ccd`

- in instruction `book:b00559162a7346b53284` from horus.dispatch.frame `book:dabff26df02e241b6dfe`
- in evidence `book:706c4e90bbe55d795628` from canary.observe.matrix `book:e3d79ebe4bd4f90b0ae3`, jacquard.rubric.rows `book:e8acdecea890beb5c670`, reaper.inquire.finding `book:278bad2183e13a12fb32`
- out decision `book:9b01837d776628bd631a` to horus.dispatch.decision `book:f8812ece2e2d0c42f3b1`

## Hecate

Enumerates: expands to what should be there and reduces what should not. In a build she only lists test cases.

### hecate.enumerate `book:90fa1d8068984cc81097`

- in slice `book:1dff2e5be18b1077ff13` from legis.admit.slice `book:680de1a776c86fe8a015`
- out case_list `book:967e6b51a5a1d4c92743` to megistus.testgen.case_list `book:f6fc5af80b8c5b8fc452`

### hecate.expand `book:f9b514a7b15363016569`

- in charter `book:a9d2cd35c7f3fc2d4f6a` from owner
- in artifact `book:b5517a58bf971efbeb34` from owner
- out artifact `book:529c1ac7c75ab43592ce` to owner
- out outcome `book:ade19ae7f70044f3469e` to owner
- out ledger `book:f5e3cbeef82f685a586f` to owner

### hecate.reduce `book:13e1f56a995b1c71ab50`

- in artifact `book:dcb62551c0691c70866d` from owner
- in preservation `book:5bb806cd165d4bb3f821` from owner
- in authorization `book:980faa21d7869dc7e6be` from owner
- out candidate `book:fd75a387fd4ce338acc5` to owner

### hecate.up `book:09638795531a53f45e47`

- in artifact `book:acaa1f79dd15649fe128` from owner
- out result `book:cf2ad68f2b6924f732f0` to owner

### hecate.down `book:8fc28b42e09b6c9a149b`

- in artifact `book:3361226bd889d2e39dbe` from owner
- out result `book:fc71ff202051b3fbef9c` to owner

Grammar that calls it:

- hecate-build `book:c2963bb4abc8a7e7ed49`
- hecate-default `book:795f81fd2bde5a1cae77`
- hecate-reduce `book:257dda69abece4956a93`
- triple hecate ^ `book:07ff3f6eb7aa85bd5c29`
- triple hecate expand `book:e0659d2657c286542f0f`
- triple hecate reduce `book:c9363ed5e56fed573683`
- triple hecate v `book:74392f1f19d2ff413680`

## Jacquard

States what would count as the promise being kept, before anyone builds it.

### jacquard.rubric `book:a314175e9aa899c91298`

- in commission `book:08df65402d3999298838` from owner
- out rows `book:e8acdecea890beb5c670` to ada.checkpoint.evidence `book:706c4e90bbe55d795628`, megistus.judge.claim `book:967c1efb53da38762a1d`

## Megistus

Turns specification into tests and then code, and makes the six judgments, up and down.

### megistus.testgen `book:8697fc240dc77076d070`

- in slice `book:b6bdd3ab4976a85ea9a0` from legis.admit.slice `book:680de1a776c86fe8a015`
- in case_list `book:f6fc5af80b8c5b8fc452` from hecate.enumerate.case_list `book:967e6b51a5a1d4c92743`
- out tests `book:9d2fcfbca91fa13f0ccb` to horus.run_suite.tests `book:352f4b4dea97eeeb05a4`, megistus.lower.tests `book:1334d7dfecb42eb82ede`

### megistus.lower `book:9aa9db20a0921e052af1`

- in slice `book:f3ddb22bcbf16f9390a8` from legis.admit.slice `book:680de1a776c86fe8a015`
- in tests `book:1334d7dfecb42eb82ede` from megistus.testgen.tests `book:9d2fcfbca91fa13f0ccb`
- out code `book:940a3337b77266ebb4c5` to horus.run_suite.source `book:1a81c2c3fde26777ebce`, megistus.judge.claim `book:967c1efb53da38762a1d`, megistus.up.claim `book:0009f5d0a35a07002891`

### megistus.up `book:5aabac24623172b52359`

- in claim `book:0009f5d0a35a07002891` from megistus.down.correction `book:d38cb34f3f44431fc325`, megistus.lower.code `book:940a3337b77266ebb4c5`
- out counterexample `book:006c8473ecaa36f68c17` to megistus.down.counterexample `book:bfe7028cb8a719c3a427`
- out support `book:0bf0e527c68ae2439813` to owner

### megistus.down `book:eb6a3b62cdbc79b3dcc0`

- in counterexample `book:bfe7028cb8a719c3a427` from megistus.up.counterexample `book:006c8473ecaa36f68c17`
- out correction `book:d38cb34f3f44431fc325` to megistus.up.claim `book:0009f5d0a35a07002891`

### megistus.judge `book:1bcd58729e26735c6a5b`

- in claim `book:967c1efb53da38762a1d` from jacquard.rubric.rows `book:e8acdecea890beb5c670`, megistus.lower.code `book:940a3337b77266ebb4c5`, megistus.repair.changed `book:c817bd4adb1184342003`, horus
- out G1-necessity `book:0380d04ccb171c464366` to horus
- out G2-sufficiency `book:66b5e983704fe98c7672` to horus
- out G3-discrimination `book:97269af4502f195044ab` to horus
- out G4-composition `book:b70c42b79e8ba0536df4` to horus
- out G5-reconstruction `book:936c22d506db7a12167b` to horus
- out G6-closure `book:ede7c54b9b373e2acf84` to horus
- out notes `book:12369d356d966e2beae9` to megistus.repair.failure `book:22236445928bb9b8dd52`

### megistus.repair `book:0f18da08de240c42f1a1`

- in failure `book:22236445928bb9b8dd52` from megistus.judge.notes `book:12369d356d966e2beae9`
- out changed `book:c817bd4adb1184342003` to megistus.judge.claim `book:967c1efb53da38762a1d`

Grammar that calls it:

- loop-code `book:cfe8184f5ceb6115b75b`
- loop-integration `book:5485f6ea07b3dbba2714`
- loop-join `book:5a0e2abd91c14c152bf0`
- loop-plan `book:c7d75519d1592cdb0d3e`
- loop-reader `book:7e70b5fc6877ebe40ea0`
- loop-repair `book:afdd0c8c616b16a94567`
- loop-root `book:084714e0440d6fb12f29`
- loop-test `book:4c1576065025f5e2e7a6`
- loop-wire `book:a18c0facc5cac7cbd316`
- megistus ^ `book:80cf1700ffd95dee91d5`
- megistus ^v>< `book:c4f4e2a193de64121bf3`
- megistus v `book:c4f4e2a193de64121bf3`

## Janus

Compares rival readings and finds the check that tells them apart.

### janus.compare `book:8ef20d562cc1a1fee1fb`

- in frame `book:9c0a1a91599e092e9f64` from owner, horus
- out ruling `book:5362405463effaa1eb44` to horus

## Canary

Compares what each step should have read with what it did read.

### canary.observe `book:5aa52e61fa2bcd31358b`

- in placement `book:983ba79b09f50ba71d2b` from horus.dispatch.frame `book:dabff26df02e241b6dfe`
- in read `book:13a06cd710c6d1615c13` from host
- out matrix `book:e3d79ebe4bd4f90b0ae3` to ada.checkpoint.evidence `book:706c4e90bbe55d795628`, reaper.inquire.matrix `book:1134180bd1eb8255fc78`

## Reaper

Looks across the whole settled set for the earliest point it went wrong.

### reaper.inquire `book:f14350de4c635f87d22e`

- in matrix `book:1134180bd1eb8255fc78` from canary.observe.matrix `book:e3d79ebe4bd4f90b0ae3`
- in ruling `book:bd09f4afa2a57671890a` from ariadne.audit.ruling `book:24205ae40319f117ce90`
- out finding `book:278bad2183e13a12fb32` to ada.checkpoint.evidence `book:706c4e90bbe55d795628`, horus.heal.finding `book:cef1e5bcd7327c3104c0`

## Ariadne

Rules on a stopped run: its state, first break, cause and approval point. Never repairs.

### ariadne.audit `book:68d605f8d7796c3ffe7b`

- in session `book:acc700aa1c23b98934f1` from horus
- in report `book:0ed140b5fe3ffb3bb0d5` from horus.run_suite.report `book:0565cc92dd430da00782`, horus.spot_heal.status `book:ba7bd2f56922fbc40cb2`
- in canaries `book:34d2b98a6bf809226e80` from horus.run_suite.canaries `book:1697cdd87b34604155e0`
- in spec `book:e6142d936da231497172` from legis.admit.slice `book:680de1a776c86fe8a015`
- in ast `book:1a7b8f6da5ffdabd842c` from horus
- in asked `book:20ef20658d7e5f7ed412` from owner
- out state `book:d032c21047ef4ad09b87` to owner
- out canary_status `book:d42ae0b993c2b9e72348` to owner
- out class `book:f480ea8ec34ccd5eff26` to owner
- out next_action `book:8a2d52387cff5ef32034` to owner, horus
- out ruling `book:24205ae40319f117ce90` to horus.audit_ruling.record `book:c3a191f1ab96f0b5132b`, reaper.inquire.ruling `book:bd09f4afa2a57671890a`

## Not Patrons

horus.run_suite is a script: runs every test into one central report.

### horus.run_suite `book:588241d329b0bc460ee0`

- in tests `book:352f4b4dea97eeeb05a4` from megistus.testgen.tests `book:9d2fcfbca91fa13f0ccb`
- in source `book:1a81c2c3fde26777ebce` from horus.spot_heal.patched `book:5dd16260e98cccc7221d`, megistus.lower.code `book:940a3337b77266ebb4c5`
- in plan `book:d6ee7cad61e9c60480b5` from host
- out report `book:0565cc92dd430da00782` to ariadne.audit.report `book:0ed140b5fe3ffb3bb0d5`, owner
- out red `book:11415ec2de80a83d87ea` to horus.spot_heal.red `book:7712a2923bc1a4a4ce1f`
- out canaries `book:1697cdd87b34604155e0` to ariadne.audit.canaries `book:34d2b98a6bf809226e80`, owner

horus.spot_heal is a script: repairs only the node a red test points at.

### horus.spot_heal `book:a04baa6d097c8a3cc554`

- in red `book:7712a2923bc1a4a4ce1f` from horus.run_suite.red `book:11415ec2de80a83d87ea`
- out status `book:ba7bd2f56922fbc40cb2` to ariadne.audit.report `book:0ed140b5fe3ffb3bb0d5`
- out patched `book:5dd16260e98cccc7221d` to horus.run_suite.source `book:1a81c2c3fde26777ebce`

examiner.independent is a role: a fresh examiner who built nothing.

### examiner.independent `book:1439ec878ecdfe4f177c`

- in artifact `book:1506e5170bb2669fbdf4` from horus
- out report `book:baf98b6eba68dc4ccf01` to horus
