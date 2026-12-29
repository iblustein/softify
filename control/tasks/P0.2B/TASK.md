# P0.2B — Recovery and host-security readiness

Authorization: owner approved progression to Phase 0.2B on 2026-12-29. This approval covers the checks and reversible, non-access-changing preparation below. It does not by itself approve disabling an access path, altering network exposure, creating a privileged identity, changing existing credentials, or deploying anything.

Purpose: establish a verified recovery path and safe security-change procedure for the foundation environment before live autonomous agents are enabled. Read `control/protocol/COMPLETION_AND_REPORTING.md` and the prior sanitized reports first. Use the existing authorized execution environment and local protected evidence.

## Execution
1. Establish baseline: current authorized access and recovery availability, service identities and separation, resource readiness, existing workload health and test baseline. Independently rerun the existing scoped synthetic foundation tests if available. Record pass/fail/skipped and whether execution was actually observed.
2. Review effective access and network policies, authorization, process isolation, local permissions, auditability and operating system maintenance status. Inspect without exposing credentials or sensitive values. Do not probe external systems.
3. Verify whether an independently usable, owner-approved administrative access path and out-of-band recovery mechanism exist. A current shell is not proof of recovery. A second independent access test must demonstrate access and required privileges; use only already authorized identities and credentials. Do not copy personal/privileged credentials or create a new privileged account without owner approval. If provider-console access cannot be verified from the execution environment, mark it as owner verification required.
4. Prepare a rollback procedure for proposed security changes: protected backups, syntax validation, safe reload strategy, timed recovery/rollback where appropriate, explicit pre/post checks, fresh independent connection and existing-workload continuity. Validate the procedure using a harmless isolated fixture or dry run; do not test failure by cutting off live access. Clearly distinguish real verification from simulation.
5. Implement only clearly scoped, reversible, non-access-changing preparation (e.g. local protected validation/rollback tooling that does not alter access or live services), with before/after tests. No changes are necessary if the safe prerequisites cannot be met. Do not change SSH/authentication policies, firewall/network rules, privileged accounts, existing services, disk/mounts, deployment settings, credentials, or legacy workloads. Do not invoke live model APIs or provision bot credentials in this task.
6. Re-run applicable foundation and continuity tests. Compare baseline and after state. If any regression or unsafe condition is found, stop, revert only your own reversible changes if safe, and report BLOCKED/PARTIAL.

## Acceptance
- Baseline and post-checks recorded; exact scope and PASS/FAIL/SKIPPED distinguished.
- Existing authorized access and workload continuity preserved.
- Recovery path and independent access checks explicitly verified or marked blocked; no implied success.
- Rollback procedure is validated to the extent possible without breaking live access.
- A bounded private remediation plan identifies each proposed access-changing action and prerequisite, with no actual access-changing action executed in this task.
- A safe decision is available for the owner: whether to approve the next bounded security action, or proceed to agent identity and communication validation if no change is needed.

## Reporting
Keep detailed host findings, configurations, raw commands/logs, internal identifiers and evidence on the authorized host under existing protected access. Only publish the approved sanitized summary: `control/tasks/P0.2B/reports/verifier/001.md`. Include generalized findings, actual test counts, status, limitations and next decision, not operational details or exploitable weaknesses. Do not publish scripts/configuration from the host in this task. Review staged diff and commit only the safe report to `softify-control`; verify immutable remote commit and report readback. Notify the configured private Slack control channel with exact immutable report link and status using an already authorized sender. If sender or Git access is unavailable, report the blocker honestly without seeking credentials or posting raw evidence. Stop after reporting. No push to main, merge or deployment.
