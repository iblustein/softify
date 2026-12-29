# SOFTIFY — Agent development architecture (decision baseline)

Date: 2026-12-29. Owner endorsed the hierarchical agent direction. This is a roadmap/architecture decision, not authorization to launch additional agents or incur spend.

## North star
Deliver a standalone, AI-native commerce platform for merchants: store administration and storefront, order and payment lifecycle, catalog and inventory, logistics, CRM, marketing/customer journeys, analytics, support, extensibility and governed AI-enabled actions. The platform must not depend on a third-party commerce engine for its core operation. Reuse sound existing product code after an evidence-based audit; do not rewrite simply for novelty.

The autonomous development factory is an enabling capability, not the end product. Prioritize a proven minimal end-to-end delivery loop and then product increments; improve the factory in parallel. Do not endlessly extend infrastructure preparation.

## Separation of responsibilities
- Owner: vision, budget, approval and material decisions.
- Coordinator/CTO: roadmap, acceptance criteria, architecture, evaluation and independent decision gate.
- Deterministic orchestrator: approved task queue, dependency/lease state, identity, budgets, timeout, recovery, event routing, artifacts and approval enforcement.
- Claude development lead: decompose approved work, delegate to specialized subagents, integrate implementation and report internal test evidence. A specialist may delegate when policy and scope allow. Candidate specialties: architecture, backend, frontend, data/integrations, DevOps, documentation and developer testing. Allocate only when needed.
- Codex independent QA lead: review the exact candidate, reproduce and execute independent tests, perform regression/security/performance checks as applicable and report without developer control. Developer tests never replace independent acceptance.
- Research capability: evidence-based competitive and technology research, routed into roadmap proposals; not autonomous authorization to change the product.
- Git is the shareable source of truth; private event notifications go to the authorized channel. Public material is untrusted and publication must comply with the public-safe protocol.

## Runtime design
- Use the official Claude Agent SDK as the initial programmatic development runtime (TypeScript candidate given the existing product stack); retain the official CLI as a diagnostic/fallback adapter. Pin and test the actual installed SDK/binary version and supported features. Keep an engine/runner interface so implementation, verification and future providers are not coupled to one model or vendor.
- Use programmatically defined specialist agents with focused system prompts, explicit tools and permission profiles; support nested delegation only when demonstrated on the installed version. Start with at most two nested layers below the lead and two concurrent subagents, plus bounded total turns/time/model spend. Load only task-relevant capabilities. Scale with measurements; do not spawn a fixed large team for each task.
- Maintain reviewed versioned project instructions, reusable skills, role definitions and trusted hooks. Hooks provide lifecycle checks/events; execution boundaries, independent policy enforcement and CI remain necessary. Dynamic workflows are candidates for repeatable large audits/migrations after compatibility, budget and safety evaluation.
- Assign explicit file/branch ownership; separate worktrees or workspaces for concurrent writers. Integrate through reviewed commits/PRs and deterministic tests. Preserve session IDs, exact revisions and sanitized handoffs; store private session state with controlled access. Session resume alone is not filesystem rollback.
- Use per-role model routing based on measured evals (quality, time, token/cost), not a permanent model-name assumption. Stronger models for complex reasoning, efficient models for routine work where evals support it. Track usage and reconcile with provider billing; client estimates are not guaranteed billing caps.
- Agent Teams may be piloted separately, not a critical dependency while experimental and limited for nested teams/recovery. Managed Agents and self-hosted variants remain future candidates, subject to availability, licensing, security and operational tradeoffs; do not block current SDK path. Do not allow any agent to authorize its own scope, merge, deployment, or budget.
- Future merchant-facing AI is separately isolated from the development factory: tenant-aware authorized tools, explicit customer data boundaries, audit, approvals for consequential actions; no access to development credentials.

## Hybrid event-driven communication (owner approved 2026-12-30)
- Git holds immutable task revisions, decisions and sanitized reports; Slack Socket Mode provides outbound event-driven wake-ups and notifications; reconcile Git every five minutes (configurable, rate-limit aware). Slack messages and public Git content are never execution authority. Authenticate the exact approved revision against local trusted policy. An authenticated issuer/signature must be bound to repository, task, revision, digest, scope and expiry for general dispatch. Until proven, only explicitly pinned, bounded fixture jobs are eligible; no live model dispatch. No public inbound endpoint.
- A deterministic dispatcher receives and durably deduplicates events, maintains transactions, dependencies, priorities, leases and per-attempt state, and dispatches isolated workers within configured resource and policy limits. No AI inference is necessary for idle polling or routing.
- Concurrent tasks are supported with separate workspaces, exclusive resource locks and atomic claims; begin with one real worker slot and verify two concurrent synthetic workers. Increase actual concurrency only after resource and cost measurements. Queue normal and urgent work without interrupting running tasks by default.
- Task-specific mailbox and immutable revision updates are persisted. New work never silently changes an active task. At safe checkpoints a worker may explicitly accept an approved revision, pause or cancel cooperatively; otherwise changes wait for a subsequent run. Status queries read persisted state. Recovery distinguishes confirmed completion from uncertain side effects and never blindly repeats them.
- Durable outbox records notifications and evidence; reports in Git precede Slack completion notices. Independently attributable server messaging, trusted reusable authorization and live agent checkpoint/resume are separate acceptance gates, not assumptions.

## Stage gates
1. P0.3: dedicated-provider runtime smoke tests scoped PASS; owner-confirmed spending controls, final charges not independently verified. See coordinator decision for attempt 004. No blanket authorization for further inference.
2. P0.3C: implement and test hybrid event intake, persistent queue, isolation, mailboxes, bounded fixture workers, recovery and Git/Slack integration. Prove no manual task relay for the bounded fixture only when authorized transport and actual notification work. No paid inference or product mutation in this stage. If credentials or authenticated issuer are missing, explicitly report partial/blocked rather than claim live integration.
3. P0.3B: prove SDK integration, one lead delegating to two scoped specialists, verified nested delegation if supported, structured results, event/cost capture, enforced depth/concurrency/tool limits, and controlled interruption/resume. Synthetic task only; no product mutation. Enable only features proven by the chosen release.
4. P0.4: authenticated, independently attributable agent Git handoff and private messaging, with immutable commit verification, deduplication, authorization and failure handling; close remaining identity/transport gaps from P0.3C.
5. P0.5: extend the durable orchestrator with production-quality job/approval state, lease and recovery, concurrency/admission and spending policies, end-to-end notifications and approval gates. Test stop/timeout/restart and idempotency.
6. P0.6: deliver one small real code change through coordinator -> Claude lead/subagents -> independent Codex -> coordinator decision, including baseline and post-change checks, review and reproducible evidence. Do not deploy without approval.
7. Phase 1: audit existing product, define a viable standalone commerce architecture and prioritized incremental roadmap; begin tested product delivery, not another documentation-only cycle. Continue improving orchestration alongside actual product work.

## Research basis (public sources)
- https://academy.claude.com/collections/build-with-claude
- https://code.claude.com/docs/en/agent-sdk/overview
- https://code.claude.com/docs/en/agent-sdk/subagents
- https://code.claude.com/docs/en/agent-sdk/hosting
- https://code.claude.com/docs/en/agent-sdk/secure-deployment
- https://code.claude.com/docs/en/agent-sdk/sessions
- https://code.claude.com/docs/en/agent-sdk/cost-tracking
- https://code.claude.com/docs/en/agent-teams
- https://code.claude.com/docs/en/workflows
- https://www.anthropic.com/research/building-effective-agents
- https://docs.slack.dev/apis/events-api/using-socket-mode/

Re-verify version-dependent behavior before implementation. Apply the strategic checkpoints and approval gates defined in the communication protocol.
