# P0.4A — Attempt 001 readiness

**PASS for offline adapter tests. BLOCKED for authenticated workstation-independent admission.** No autonomous TANK acceptance claimed.

[Task](https://github.com/iblustein/softify/blob/2b3b8c55d36b8ed3efe49ed6529cb82a6ebc5b58/control/tasks/P0.4A/TASK.md) · [Supervised GO](https://github.com/iblustein/softify/blob/667ad2b75e0fc6cdbfcd12c3a87bddec9f5b7574/control/tasks/P0.4A/GO-001.md) · [Candidate 212d6b8cc2d18150854c1457512c03814462a027](https://github.com/iblustein/softify/commit/212d6b8cc2d18150854c1457512c03814462a027)

TANK, supervised IDE implementer, prepared the candidate locally and ran the tests on the server using remote tools. Four candidate files matched immutable GitHub readback. Production LINK was observed only. No NEO, TRINITY, model execution, provider request, live dispatch, credential enrollment, deployment or service change occurred.

## What ran

The new adapter reuses LINK's event filter and durable handoff, single-slot queue, fenced attempt, worker pool, recovery, outbox and publication provenance checks. No new scheduler or listener. Tests ran in a disposable non-root sandbox with external networking disabled and no runtime credentials. The actual fixed Python fixture ran as a bounded subprocess with an empty environment, private attempt directory, Landlock and seccomp. It tests parent-directory and socket denial. Only its exact 17-byte proof can yield a controller-authored report. The tests exercise process isolation under a disposable identity. Dedicated live OS identity separation remains unproven.

Installed Codex CLI 0.173.0 ran only version and exec help checks against a read-only executable. Confirmed JSON events, ephemeral sessions, user configuration exclusion, sandbox and output schema flags against installed help and the [official noninteractive interface](https://developers.openai.com/codex/noninteractive/). The temporary home produced a helper-alias warning during inventory. The version and help checks succeeded. No model response or live Codex sandbox operation was tested.

| Suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Existing LINK baseline | 157 | 0 | 0 |
| Targeted adapter | 22 | 0 | 0 |
| Combined final run, including those 22 | 179 | 0 | 0 |

The combined run took 54.1 seconds. Passive sampling indicated spare CPU and memory with no swap use. Live capacity remains unmeasured.

The tests rejected altered grants, wrong sender, origin, channel, task, candidate, role, nonce, budget, stale events, failed acknowledgments, altered queue state, replay and competing controllers. They verified cancellation, timeout, retained uncertain locks, stale completion denial, workspace separation, tampered proof rejection and exact attempt correlation. An interrupted Git create reconciled by readback without a second create. A changed body or mismatched publisher blocked notification. Interrupted notification remained ambiguous without a resend.

The authenticated transport connection and private approval issuer were simulated. The tests used an ephemeral MAC over the precise grant. Git and Slack test doubles exercised ordered create, provenance, immutable readback and notification. The existing live broker is pinned to the earlier fixture and cannot publish a TANK report unchanged. Only ordinary supervised handoff commits and the audit notice are real publication activity.

## Authorization gap

The existing transport checks application, workspace, channel, sender, origin, freshness and acknowledgment. It can carry a wake. It cannot establish that the owner approved the exact task or that a particular coordinator conversation produced it. The earlier fixture used a separate local approval. The supplied GO commit was unsigned. Protected branch and tag rules constrain writes, with authorized bypass categories and a separate reports publisher exception. Neither author fields nor a public SHA convey runtime authority. The deployment workflow targets main on push and also has a manual trigger. Neither was used.

No separately trusted no-IDE grant issuer or dedicated server TANK identity was verified. The template is inert. The earliest safe next step is for the owner to approve one dedicated issuer and enroll its verification key with LINK through an authenticated administrative channel. A separate authenticated approval screen or existing trusted signer must show the exact grant before signing. Keep the signing key outside the worker and LINK. Have the coordinator send only a wake after approval. Validate the signed grant locally and consume its nonce durably before starting work. Do not promote the synthetic test key or accept a Slack-only fallback.

## Proposed next one-shot proof — separate approval required

1. Review a fresh immutable manifest at `control/tasks/P0.4A/fixture-001.json` with project, repository, control branch, candidate and content digest, TANK role, one action, attempt, verified sender context, report base and destination, nonce, expiry of at most five minutes and budget. Bind the grant to the new reviewed adapter build. Test signature failure, expiry and replay before activation.
2. Provision a dedicated non-login TANK identity and isolated empty workspace. Keep LINK, broker, TRINITY and NEO credentials inaccessible. Separately approve a broker policy restricted to adding `control/tasks/P0.4A/reports/implementer/fixture-001.md` on the reports branch. Preserve the earlier broker and routes. Verify a deterministic zero-spend acceptance first.
3. Only after new owner and ARCHITECT approval, use the pinned server Codex exec interface with read-only sandbox, ephemeral mode, no user configuration, strict schema and JSON events. Allow one synthetic calculation, no shell, tools, product data or model-owned publication. A dedicated service gateway must enforce model, input, output, request and cost limits independently of CLI flags. Proposed maximum one slot, one CPU, 1 GiB RAM, 64 MiB temporary storage, 60 seconds, 16 KiB event output, one inference request and USD 0.25 estimated reservation. No retry. Select and review a priced model, verify current controls and remaining funding, dedicated enrollment, network confinement, worker lease renewal, idle baseline and rollback before admission. Block if limits cannot be enforced. These proposed limits are not active.
4. Require one correlated claim and proof, exact report contents and immutable signed publication verified before one LINK notice, then independent readback without an IDE relay. On failure disable only the new route, revoke its grant, stop its isolated worker, retain uncertain state and reconcile without replay. No broader dispatch.

Post-checks found LINK connected and idle with the same process, no restarts, one prior job, attempt, proof and sent outbox entry, no locks and no publication socket admissions. Queue and transport integrity checks passed. Both prior live consumption markers remain present. Attempt 005 remains unarmed. P0.3B live acceptance remains partial. Stop for ARCHITECT review.
