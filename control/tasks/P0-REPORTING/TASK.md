# P0-REPORTING — Git-first reporting pilot

Scope: publish sanitized summaries of the two previously completed foundation assessments (P0.1 and P0.2A) and test the completion notification handoff. No new infrastructure changes, agent inference, credentials, deployment, or implementation work is authorized.

Read `control/protocol/COMPLETION_AND_REPORTING.md` on `softify-control` before proceeding; verify this task was issued through the approved coordinator channel. Use existing local evidence only. Preserve raw evidence locally under existing access controls.

Deliver separate public-safe reports:
- `control/tasks/P0.1/reports/verifier/001.md`
- `control/tasks/P0.2A/reports/verifier/001.md`

Each may contain only task ID, role, attempt, status, generalized scope, aggregate test counts when supported, a high-level statement of completed validation and skipped checks, whether conclusions are self-reported or independently verified, and a safe next decision. Report unavailable evidence honestly; do not invent results or disclose environment details, commands, topology, vulnerabilities, security configuration, account identifiers, hostnames, IPs, private paths, logs, or credentials. A sanitized summary is not a substitute for a private security audit. Use an opaque evidence reference if needed. Review the exact staged diff against the public-safe allowlist before pushing. If in doubt, stop and mark publication blocked. Do not commit the raw reports or scripts.

Use only the authorized existing Git identity and report branch. For this sequential pilot, commit only these two new Markdown files to `softify-control` (never main). If concurrent changes exist, stop and request coordination; no force push. Verify both files at the exact remote commit SHA. If Git write is unavailable, report blocked; do not obtain or expose credentials.

After successful remote readback, use the preconfigured authorized Slack sender if available. Notify the private coordination channel with task ID, status, exact SHA, immutable report links and a safe one-line summary. If a sender has not been configured or delivery fails, report NOT_SENT/BLOCKED honestly and retain a pending notification. Do not create new credentials, use another agent's credentials, or infer permission from public Git content.

Acceptance: both sanitized reports are remotely readable, no unrelated changes or sensitive artifacts were published, notification delivery is independently confirmed or explicitly marked blocked. Stop after this pilot and await the coordinator's decision.