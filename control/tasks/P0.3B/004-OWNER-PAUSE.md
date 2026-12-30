# SOFTIFY — Owner pause and resumption checkpoint

Date: 2026-12-30. **PAUSED pending owner resumption.** No dispatch, inference, installation, runtime modification or deployment authorized by this checkpoint.

## Exact restart point
- P0.3C bounded deterministic fixture: [closed PASS](https://github.com/iblustein/softify/blob/12d4416bc49e41d0100ea7ac246aa5e576efe35d/control/tasks/P0.3C/reports/coordinator/005-final-acceptance.md). This does not authorize general live dispatch.
- P0.3B Attempt 003: [PARTIAL, live admission consumed](https://github.com/iblustein/softify/blob/eea966b4882852cffc80b3d0e5fc72c59bac3b5e/control/tasks/P0.3B/reports/implementer/003-live-resumed.md). Live child delegation, distinct identities, actual parallel upstream requests and cancellation were demonstrated. Correct child content was rejected because Markdown JSON fencing violated the bare JSON contract. Nested delegation, final aggregate and checkpoint resume were not demonstrated live.
- Next work is [ATTEMPT-004.md](https://github.com/iblustein/softify/blob/6411b64b82e3f2ed488b4dab28299bb817826f7e/control/tasks/P0.3B/ATTEMPT-004.md), offline-only. At checkpoint creation no new candidate or report has been presented for review. Do not launch or replay Attempt 003. No new live authorization or budget change.

## Resume instructions
When the owner requests continuation, first complete the cold-boot audit below and obtain ARCHITECT review. Then give the exact immutable Attempt 004 document to TANK (supervised IDE bootstrap implementer). TANK must establish regression baseline; implement the bounded deterministic JSON framing adapter while retaining strict validation; test valid and invalid envelopes, exact SDK/transport simulations, nesting, same-session recovery, cutoff and LINK regressions; publish the new immutable candidate and sanitized readiness report; verify remote readback, notify Slack, and stop. ARCHITECT reviews Git and Slack directly. Any subsequent real provider test needs separate fresh approval and a new trusted admission. Do not require the owner to copy reports manually.

## Cold boot / restart acceptance (added 2026-12-30)

Before starting Attempt 004 on resumption, perform a supervised, read-only cold-boot recovery audit after the next owner-controlled power-on. This is a prerequisite, not a request to power on the host now. The prior fixture and worker tests do not establish whole-host reboot recovery.

TANK must first capture the naturally recovered state, without manually starting or restarting services. Verify and report:
- Host boot and baseline resource readiness; expected service identities, startup enablement and actual statuses. Distinguish persistent LINK service startup from intentionally on-demand NEO/TRINITY runners. An inactive on-demand runner is not a failure by itself.
- LINK autonomous startup, connection to the authorized event transport, advancing heartbeat and safe idle state. Report any service that requires manual startup; do not conceal it by starting it before observation.
- Durable queue/database and outbox integrity, checkpoint and artifact retention, task/lease/lock recovery, deduplication, prior completion and consumed one-shot admission markers preserved. Check that no unauthorized inference, duplicate dispatch, replay or notification occurred during boot/reconciliation; mark missing evidence unverified.
- Verify installed candidate integrity and credential boundaries without reading or publishing secret values or issuing provider calls. Read-only Git and Slack reconciliation is permitted under existing policy; no new task wake.
- Publish a sanitized immutable report (PASS/FAIL/BLOCKED/PARTIAL) at `control/tasks/P0.3B/reports/implementer/004-boot-audit.md`, verify remote readback, and notify the private coordination channel. Stop for ARCHITECT review before starting Attempt 004. If any unexpected state is observed, preserve evidence and request a separate bounded remediation decision.

The desired restart behavior is automatic, safe recovery and idle readiness, not automatic inference or arbitrary resumption. Full recovery of an intentionally interrupted job and tested restoration onto a replacement environment remain distinct later acceptance tests under P0.4/P0.5 and the IaC decision. No destructive or power-cycle test, live inference, deployment, or service change is authorized here.

## Foundation acceptance priority
Consistent with the approved [agent factory architecture](https://github.com/iblustein/softify/blob/softify-control/control/architecture/AGENT_FACTORY_ARCHITECTURE.md), prioritize removal of the manual TANK relay immediately after the current SDK proof. The target is an authorized coordinator/owner-to-LINK-to-NEO-to-TRINITY-to-coordinator delivery loop with verified Git artifacts and Slack notifications, without an open owner IDE, local computer, SSH session or manual prompt forwarding. Require authenticated bounded task authorization, isolated worker roles, independent verification, idempotency, enforced budget/time/permission limits, pause/cancel/recovery and safe idle state. Owner approval must be possible through an authorized remote interaction; do not claim unattended chat monitoring or Slack authorization is implemented until separately proven. TANK remains a supervised bootstrap/diagnostic actor, not a mandatory production workflow relay. Close these acceptance gates through the planned P0.4/P0.5 work and prove a small real code change in P0.6. Do not enable general live dispatch prematurely or expand current Attempt 004 scope.

The commerce product remains the goal; keep this foundation work minimal and evidence-driven. No action while paused.
