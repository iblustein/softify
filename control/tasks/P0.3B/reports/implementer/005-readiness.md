# P0.3B Attempt 005 — READY FOR REVIEW, offline only

2026-12-31. TANK, supervised IDE implementer, used local Git and remote isolated tests. [Task](https://github.com/iblustein/softify/blob/236269776602c00f77032837d73b5e7590bde1f8/control/tasks/P0.3B/ATTEMPT-005.md) · [Candidate e5fc34d7e52ce7a4af63fe56c3f723121fd138c1](https://github.com/iblustein/softify/commit/e5fc34d7e52ce7a4af63fe56c3f723121fd138c1). No provider calls, live inference, spend, replay, dispatch or TRINITY verification.

## Diagnosis

The retained Attempt 004 audit request and the pinned offline SDK both advertised the Agent tool with an optional string `subagent_type`. Only description and prompt were required. The tool description mentioned the generic default. The prior audit instruction named checksum informally. The previous simulator always supplied a target, masking this mismatch.

The retained audit transcript matched the SDK session and specialist identity. The nested call lacked the target. The recorded denial identifies the audit role and Agent hook but did not persist the full hook input or parent ID. An isolated reproduction through the compiled SDK and simulated HTTP upstream verified the absent field at PreToolUse, matched the parent to the audit start, and sealed at five admissions. No checksum launch, subsequent admission, checkpoint or completion occurred. These observations establish why the reservation failed. They cannot establish why the model omitted the field.

## Supported correction

Anthropic documents [default selection and disabling built-ins](https://code.claude.com/docs/en/agent-sdk/subagents) and [nested foreground execution](https://code.claude.com/docs/en/sub-agents). With SDK 0.3.352 and CLI 2.1.352, the documented disable switch removed five extra agents including general-purpose from initialization, retaining exactly four named specialists. The nested schema still advertised an optional target. The runner checks the named set, explicitly instructs audit to call Agent once in the foreground with `subagent_type="checksum"`, and preserves strict rejection without inferring or injecting a target.

Tests inspect the actual nested schema and system prompt. The runner records limited denial correlation privately. The prior SDK, model, tools, resource constraints, timers, budget and authorization checks remain unchanged. Attempt 005 has a distinct unarmed task and marker. Both prior consumed markers remain present.

## Evidence

| Check | Baseline passed | Candidate passed |
|---|---:|---:|
| Strict compilation | 1 | 1 |
| TypeScript | 77 | 77 |
| Gateway and transport | 13 | 13 |
| Pinned SDK with simulated HTTP upstream | 9 | 18 |
| Restart refusals | 9 | 18 |
| LINK regression | 157 | 157 |
| Total | 266 | 284 |

Zero final offline failures or skips. Both bare and fenced responses passed in opposite completion orders with 117–122 ms measured request overlap. Explicit simulated delegation correlated the checksum permit to audit, produced the exact aggregate and resumed the same session without new delegation. Missing, wrong, default, unknown, fork, duplicate and invalid-parent cases failed closed.

At the depth limit the child had no Agent tool and the CLI returned a tool error. No deeper specialist launched. The CLI omitted the unsupported background flag from the hook input and executed the named child in the foreground. The child stopped before audit completed. This was foreground enforcement, not a hook rejection. Direct policy tests still reject a true background flag.

All six changed files matched remote readback and tested hashes. A concurrent architecture-only update was preserved. LINK remained connected and idle, with zero restarts, locks or queue backlog.

**Live nested compliance remains unproven.** The model can still omit a target. Recommend proceeding with the workstation-independent handoff priority. A separately approved lead-managed exercise could combine the two validated specialist results and verify recovery without requiring nested delegation. No future live test is armed. Fresh owner approval, cumulative accounting, private preflight and coordinator GO would be required. Await ARCHITECT review.
