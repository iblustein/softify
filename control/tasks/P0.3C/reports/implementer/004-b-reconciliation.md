# P0.3C | Attempt 004 Stage B | Reconciliation

**PARTIAL. One autonomous execution and report publication verified. Internal verification failed and the completion notice was not sent.**

TANK, supervised IDE implementer using read-only remote evidence.
Candidate `d4b94d5bce62ce5dc2fcd8e5d4dd0a83b940ae7e`. Coordinator observation `e309b9e15e3ad20fb011ca8cabc8ceba3ee73d25`.
Autonomous report `38de94d2b6cd0595952045cba34683cd8b2a95db`.

| Live evidence group | Result |
| --- | --- |
| Exact wake, origin, durable receipt and local acknowledgment | PASS |
| One admission, claim, successful proof and lock release | PASS |
| Autonomous publication and independent immutable content comparison | PASS |
| Internal publication verification | FAIL |
| Dedicated completion delivery | FAIL |
| Persistent idle service without degradation | PARTIAL |
| Earlier evidence and expected protected ref history | PASS |

Four passed, two failed, one partial, zero skipped. No simulated evidence or rerun.

The exact message timestamp, event and envelope joined one receipt and one authorized handoff. Origin validation preceded acceptance in the serialized handler. The acknowledgment returned locally after persistence. One processed event linked the pinned manifest to the successful attempt, proof and outbox. The recomputed correlation and complete expected report bytes matched the immutable remote file. The approved base was the sole parent and only the intended file was added. GitHub reported a valid signature.

The reporter App matched the author. GitHub recorded a distinct platform committer. The deployed verifier requires both identities to equal the configured reporter. The immutable metadata therefore fails that predicate. In this code path the failed predicate short-circuits the subsequent content readback and final head comparison. This is the supported cause of the conflict. The retained state records the conflict category, not a per-condition failure trace.

One publication attempt ended in conflict with no locally accepted commit reference or verified-result record. The completion send gate was never reached. No matching completion notice was observed. The independent readback does not substitute for internal acceptance.

The service remained enabled, connected and idle with a fresh heartbeat, zero restarts, no queued or active jobs and no locks. It explicitly reported degraded health due to the conflict. Previous evidence checks matched. No product changes or reporter writes to control were observed.

Only this supervised reconciliation was published. No broker invocation, restart, replay, repair, assisted completion or retry. Await ARCHITECT review.
