# FR-001 — ARCHITECT CORE (autonomous server-side coordinator)

- **Status:** Deferred / backlog — not authorized for implementation
- **Priority:** Low, behind the current infrastructure and communications milestones
- **Requested:** 2026-12-30 by owner
- **Area:** Development factory / governance
- **Dependencies:** Complete current infrastructure and independent communication acceptance; review SDK hierarchy and runtime readiness; obtain explicit owner approval of scope, budget and implementation.

## Problem and desired outcome

Today the interactive coordinator directs work in chat. A future server-side coordinator should continue approved work and coordinate development, verification, product discovery and research without requiring the owner to relay messages or keep a chat open. Preserve the interactive advisory channel for human strategy, decisions and visibility.

## Candidate solution

Introduce ARCHITECT CORE as a distinct, server-side coordinator using a suitable official OpenAI agent integration (initial candidate: Agents SDK; validate current APIs and compatibility when prioritizing this request). Do not assume an existing ChatGPT conversation, memory or connectors can be copied automatically. Use versioned shared project instructions, task/decision records and explicitly managed durable state. Design for provider/runtime independence where appropriate.

- Coordinate approved task lifecycles via LINK and the shared control plane, including NEO implementation, TRINITY independent verification, MORPHEUS proposals, and ORACLE research.
- Read evidence, assess acceptance, request remediation within approved scope, and escalate material decisions to the owner.
- Maintain an independently authenticated runtime identity, least-privilege tools, explicit scope and budget boundaries, durable state/recovery, idempotent handoffs, audit and reliable approval channels.
- Synchronize project-level decisions and sanitized reports with Git; preserve distinction between the interactive coordinator and server runtime. Do not publish private state, identifiers, or credentials.
- Run inference only when justified; idle orchestration must not require model calls. Provider costs and quotas must be separately approved and measured.
- No self-authorization, release authority, production deployment, or bypass of independent QA.

## Future acceptance (subject to refinement)

Demonstrate a bounded approved task completing its coordination cycle without an interactive session or owner relay, with independent QA, verified report publication, restart continuity, explicit approval boundaries, spend accounting, and safe failure/recovery. Prove the interactive coordinator can independently inspect the shared project state.

## Current decision

Keep this feature request in the backlog. Do not insert it into the current implementation sequence, create credentials, install runtimes, or change existing architecture now. Revisit only at a strategic checkpoint after the infrastructure and communications foundation is complete. This file is a request, not an execution authorization.
