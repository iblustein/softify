# NEO-LIVE-006 — WITHDRAWN: do not execute

Owner corrected the objective: autonomous ARCHITECT-to-LINK-to-NEO dispatch, not a repeated supervised TANK relay or direct NEO invocation. The previously documented single-run proposal below is retained solely as historical evidence and is withdrawn. No invocation/wake is authorized by this record. No execution was initiated by ARCHITECT. Existing HOLD and prior stage gates continue to apply.

---

# Historical proposal (withdrawn)

Date: 2026-12-31. Owner approved one run in coordinator chat, with USD 1 planned maximum. Strategic decision: defer autonomous server TANK and retain local supervised TANK for bootstrap/DevOps. Preserve NEO (Claude Agent SDK development lead), TRINITY (independent Codex QA), LINK and prior evidence. This scope record is not an executable runtime grant. P0.4C activation/dispatch HOLD remains unchanged; no autonomous LINK wake is authorized here.

## Task

Supervised local TANK must use the already installed, pinned Claude Agent SDK on ZION to run NEO once, directly on the server, under a fresh bounded supervised authorization. No local model response may substitute for the server NEO response. Do not replay, re-arm or alter any consumed P0.3B attempt.

Give NEO only the existing public-safe source excerpt from [proof.ts, immutable revision](https://github.com/iblustein/softify/blob/e5fc34d7e52ce7a4af63fe56c3f723121fd138c1/control/tasks/P0.3B/proof.ts) (the unframe and decode functions and their constants/imports). Verify exact source readback. Ask NEO to explain in a short structured response: (1) what unframe and decode do, (2) two concrete input rejection conditions supported by the code, (3) one bounded regression-test suggestion. No implementation or source modification. Feed the small verified excerpt as data, rather than allowing additional tool calls or broad repo access. No subagents, nesting, state resume, shell tools, network tools or other model/agent invocations.

## Execution gates and limits

Reuse the existing reviewed provider runtime, credentials, isolation and cost safeguards without exposing or copying secrets. Check current pinned SDK and supported model, prior accounting, authorized access, verified current pricing, request/input/output caps, timeout, disable automatic retries and ensure independent admission and aggregate spending controls can safely constrain a single request to the owner-approved USD 1 planned maximum, allowing headroom for uncertainty. Client SDK estimates are not guaranteed provider hard caps. If the existing controls do not support this envelope, or a fresh safe supervised invocation cannot be made with the existing installed runtime, stop BLOCKED before inference. No speculative infrastructure or harness development, service changes, credential/permission changes, new providers, extra paid preflights, additional requests, replay or new approvals. Use one fresh session, one actual NEO invocation and at most one admitted provider model request, with existing least-privilege isolation and a short timeout; no retries even on uncertain billing or response. A local administrative action may be used only within already authorized access; no new authority.

## Acceptance and reporting

Record a genuine SDK invocation originating on ZION and the actual bounded response, verify the response against the pinned source (do not replace the agent response with TANK's own answer), distinguish provider calls from tools and local orchestration, report actual invocation/request counts and usage/estimated cost with any independently observed billing limitations. No claim of autonomous LINK admission, TRINITY or hierarchical delegation. Verify safe idle and preservation of existing LINK/previous evidence. Publish a concise sanitized outcome to the normal authorized Git report path `control/tasks/P0.3B/reports/implementer/006-neo-live.md`, verify immutable remote readback, and send the matching private Slack completion notice. If protected-ref publication is blocked, do not bypass protections; retain report and local candidate evidence, send the sanitized result and explicit publication BLOCKED to the approved private channel. No secrets, raw logs, personal data, internal configuration, infrastructure identifiers or protected evidence in Git or Slack.

Return PASS only if a real server-side Claude Agent SDK NEO invocation produced a valid response under the approved limits; otherwise PARTIAL/BLOCKED/FAIL with the exact reason. Stop after this single attempt. ARCHITECT reviews the actual result before any next phase. No product mutation, deployment, new agent infrastructure, autonomous job dispatch or server TANK work.
