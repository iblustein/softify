# FR-003 — TANK on-server infrastructure and bootstrap agent

- **Status:** Backlog — not authorized for implementation
- **Requested:** 2026-12-31 by owner
- **Priority:** Recommended high, revisit immediately after current scoped SDK proof and cold-boot gate; owner decides sequencing at the next checkpoint
- **Area:** Agent factory / operator independence / infrastructure maintenance
- **Dependencies:** Trusted bounded admission, isolated runtime, independent verification and safe recovery; approved separate implementation scope and budget. Coordinate with FR-001 (future ARCHITECT CORE) without making it a prerequisite for the initial bounded server-side handoff.

## Problem and desired outcome

TANK currently denotes a human-launched Codex IDE bootstrap/diagnostic actor. Its manual interaction path makes infrastructure work dependent on the owner's open local workstation and prompt forwarding. Introduce a distinct server-side TANK runtime for approved infrastructure implementation, diagnostics, installation/configuration and maintenance work, available on demand without requiring VS Code or a persistent owner session. Retain the supervised IDE path as a documented break-glass/bootstrapping option.

## Candidate design

- Evaluate the existing server Codex installation and an official supported programmatic interface/CLI for bounded execution when implementation is approved. Reuse reviewed tooling where appropriate, but do not assume the existing IDE session, permissions, state or credentials transfer automatically.
- Route approved infrastructure assignments through LINK using an authenticated exact task/revision, bounded permissions, cost/time/turn limits, isolated workspaces, durable attempt records, explicit handoff, and immutable Git reports followed by private notification.
- ARCHITECT coordinates TANK. NEO may request infrastructure work through LINK, but cannot grant permissions, authorize spend, invoke unrestricted administration or approve its own request. LINK enforces policy deterministically; escalate changes outside the approved scope to ARCHITECT/owner. Future ARCHITECT CORE may coordinate within the same boundaries.
- TANK and TRINITY remain separate roles and execution identities even if both use Codex. Keep development/maintenance authorization separate from independent QA, distinct workspaces and credential/access boundaries; TANK must not accept its own changes. Verify exact revisions with independent QA.
- Use narrowly scoped authorized administrative procedures for necessary host changes, not standing root access or uncontrolled shell authority. Do not grant TANK permission to modify its own authorization/admission gates or secrets. Material security, privilege, runtime, billing, deployment and production changes require explicit owner approval and separately reviewed procedures. Preserve rollback, audit, refusal and fail-closed behavior.
- Operate on demand, safe idle and restart-safe. No paid idle inference. Report invocation identity and mode so supervised TANK is never confused with a dispatcher-launched TANK or TRINITY.
- Keep the existing public-safe Git/Slack protocol; never publish secrets, raw logs, private configurations, real account identifiers or sensitive infrastructure details.

## Future acceptance

From an authorized coordinator interaction without the owner's open local IDE, submit a bounded synthetic infrastructure task; LINK authenticates and dispatches it to server-side TANK. Demonstrate isolated execution, deterministic checks, independent verification, precise Git evidence, notification, no duplicate execution, bounded spend, refusal of out-of-scope requests, recovery and safe idle. Then pursue one small approved real infrastructure change with independent review. Do not claim autonomy until proved end to end.

Do not implement or activate this request now, reuse a consumed admission or bypass the current pause. Define a follow-up task and obtain approval at the next strategic resumption checkpoint.
