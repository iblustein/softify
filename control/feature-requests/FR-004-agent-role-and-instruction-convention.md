# FR-004 — Shared agent role and instruction convention

- **Status:** Deferred / backlog; record only, not authorized for implementation or activation.
- **Owner decision:** 2026-12-31.
- **Sequencing gate:** Complete and independently accept the workstation-independent execution environment first (including server-side TANK and a real bounded task initiated remotely without the owner's workstation or manual relay). Implement this convention after that acceptance and before activating the wider autonomous agent team. Do not delay or expand the current runtime/bootstrap proof to implement FR-004.

## Decision

Maintain one provider-independent source of truth for project-wide guidance and one canonical role definition per agent; avoid duplicated prompts or divergent vendor-specific instruction files. Adopt established Claude Code and Codex conventions where they apply, while retaining the existing Git-based control, reporting and approval protocol.

Proposed layout (illustrative, not provisioned):

- `AGENTS.md`: shared project principles, engineering rules, security, role selection, and pointers to canonical project records.
- `CLAUDE.md`: compatibility entry point, preferably `@AGENTS.md` when supported; add only genuinely Claude-specific guidance. Verify the installed version and effective instruction-loading behavior rather than assuming it.
- `control/roles/ARCHITECT.md`: first canonical role contract, consolidating current role responsibilities and workflow. Other roles use the same convention as they are approved (NEO, TANK, TRINITY, LINK, MORPHEUS, ORACLE). LINK is a deterministic component, not a model agent.
- `.claude/agents/`, `.claude/rules/`, `.claude/skills/`: native Claude-specific implementation adapters only when required; do not instantiate or duplicate role contracts simply by creating a file. Explicitly select the role and load the exact authorized canonical revision at runtime; ChatGPT chat does not automatically read Git files merely because they exist.

Each canonical role contract covers identity, mission, responsibilities, authority, constraints, workflow, communication, definition of done and context recovery. Keep role names and authority independent of the chosen model/provider. Preserve the Owner approval, separation of implementation and independent QA, immutable reporting, least privilege, budget, and no-self-authorization rules already in the protocol.

Existing `control/architecture/AGENT_FACTORY_ARCHITECTURE.md` and `control/protocol/COMPLETION_AND_REPORTING.md` remain authoritative in their respective scopes. Refer to them instead of creating conflicting copies. Respect branch protection, reviewed revisions, and public-safe publication. Keep credentials, private runtime details and personal or customer data out of Git. A role definition or instruction file is not runtime authorization.

## Future acceptance

1. Independently confirm the workstation-independent environment acceptance and record the owner's decision to resume FR-004.
2. Create and review only the initial shared instruction entry points and ARCHITECT role contract; agree how the canonical control-branch revision is loaded by the relevant runtimes without drifting from product-branch instructions.
3. Verify actual instruction loading in the target Claude Code/Codex runtimes and the explicit ChatGPT handoff. Ensure no duplicate/conflicting guidance and no expansion of grants.
4. Extend to the remaining roles before their wider autonomous activation, in line with approved scopes and runtime identities.

Do not implement, merge runtime/config changes, activate agents, issue credentials or spend provider budget under this deferred record.

## References

- https://code.claude.com/docs/en/memory
- https://code.claude.com/docs/en/sub-agents
- https://developers.openai.com/cookbook/examples/codex/workflow_review/readme
