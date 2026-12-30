# P0.3C | Attempt 004 Stage B | Readiness

**PARTIAL — independent wake permitted only after the dedicated READY notice.**

TANK, supervised IDE implementer with remote tools. LINK is the deterministic service.
Stage A acceptance `e3b3076bef9e888c446cfe15f183c34faaf3247d`. Stage B candidate `d4b94d5bce62ce5dc2fcd8e5d4dd0a83b940ae7e`.

## Verification

| Run | Passed | Errors | Skipped |
| --- | ---: | ---: | ---: |
| Dispatcher baseline | 71 | 0 | 0 |
| Receipt baseline | 23 | 0 | 0 |
| Initial Stage B implementation | 26 | 0 | 0 |
| First combined run | 123 | 1 | 0 |
| Corrected combined run | 124 | 0 | 0 |
| Committed candidate under isolated listener account | 124 | 0 | 0 |

Runs overlap. New tests initially reproduced the missing implementation and missing read-only recovery behavior. The first combined run exhausted a simulated response sequence during the final head check. Extending the test responses preserved the verification requirement. The final suite combines both baselines and 30 Stage B checks.

The isolated suite exercised real deterministic test workers and local socket exchange with simulated external effects. Checks included wrong origins, automation, stale or pre-readiness inputs, missing acknowledgment, old revision and destination, pin mismatch, duplicates, interruption, conflicting content, identity mismatch and ambiguous delivery. Only the initial publication attempt can request creation. Subsequent recovery is read-only.

Live preflight verified the approved manifest, origin binding, dedicated Slack identity, channel membership, GitHub App grants and repository selection, effective ref rules, expected report branch base and absence of the fixed destination `control/tasks/P0.3C/reports/implementer/004-link.md` on `softify-reports`. Rule inspection used no protected write probes. Invalid broker input was rejected. Prior listeners were inactive at handoff and previous evidence remained intact.

This supervised report precedes service activation. LINK must verify the immutable report before announcing READY. Live acceptance is pending the sole independent ARCHITECT wake, exact durable correlation, one successful execution, autonomous publication with immutable readback, dedicated completion and healthy idle state. No prior replay, product changes or model calls. No operator assistance for closure.
