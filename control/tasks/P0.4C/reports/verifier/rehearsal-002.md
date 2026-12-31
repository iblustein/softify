# P0.4C | Independent installation readiness review

**Disposable rehearsal PASS. Controlled host installation BLOCKED. Live activation HOLD.**

TANK, supervised verifier, full attempt 002 under [rehearsal approval 001](https://github.com/iblustein/softify/blob/a37aa2601e538b5d4c860cb9619c875bc174b7bd/control/tasks/P0.4C/REHEARSAL-001.md). The owner ran the isolated procedure. The verifier inspected the pinned inputs, harness, retained output and completion records, and independently repeated only read-only host and cleanup checks. The rehearsal was run once for this attempt. No separate system journal record was available to the reviewer.

The [reviewed remediation](https://github.com/iblustein/softify/blob/57a1acfd433bccca714a09af859e76f8ba61481f/control/tasks/P0.4C/reports/implementer/remediation-001.md) and embedded candidate both matched SHA-256 `bd59d4c7a78f7357986b6ab0ae39f0decfd6180a47b3cb969b00906695971a2b`. The original candidate also matched its previous pin. Earlier failed evidence and the successful dependency preflight remain preserved.

| Gate | Result | Evidence and limits |
| --- | --- | --- |
| Regression | PASS | 267 success markers, 267 tests in 55.139 seconds, final OK. The single combined count includes 218 baseline and 49 remediation checks. The isolated dependency checks also passed. |
| OS isolation | PASS in rehearsal | Four distinct temporary Linux identities. All 12 directed cross-role private-state reads were denied. Real local peer checks, one successful deterministic worker attempt, sent outbox state and no remaining locks. |
| Installation | PASS in rehearsal | Rendered and copied the package into a disposable prefix, compared its contents and all four unit files. No production account provisioning, service startup or installed-unit behavior was tested. |
| Rollback and preservation | PASS in rehearsal | Disposable installation and test state removed. Fresh comparison matched the retained host baseline. The transient unit, control group and transient definition were absent. Existing LINK remained active with unchanged process and start evidence. These checks cover the recorded invariants. |
| Live integration | HOLD | Coordinator event, owner interaction, external publication and notification were synthetic. Live enrollment, dedicated connections, installed identities and autonomous delivery remain unverified. |
| Installation location | BLOCKED | The required host runtime location still exists, empty and unchanged. No matching active listener was observed. Its provenance and release for reuse were not established. The isolated run used a private replacement. The approved package requires a fresh location. |

## ARCHITECT decision

Keep the hold. Obtain a separately authorized disposition of the existing location, preserving prior evidence. Require verified absence before provisioning. Do not adopt, delete or change it during this review. No candidate change is indicated by the regression results.

After explicit release, recheck the exact package, fresh locations, role separation and reporting controls. The [fixture](https://github.com/iblustein/softify/blob/57a1acfd433bccca714a09af859e76f8ba61481f/control/tasks/P0.4C/fixture-001.json) destination was absent on the reports branch at `626beb4591be54f0d112dc8a7db4e7c353228ac4`. Recheck the current head and destination before binding a fresh one-use window. Verify live idle readiness before any independent coordinator wake. Require direct owner approval. Allow one zero-provider fixture only. Verify immutable publication before notification. Stop on ambiguity, preserve evidence and reconcile without replay.

No live activation, dispatch, provider call or product change was performed. This report confers no runtime authority.
