# FR-002 — Reusable and cloneable agent factory layer

- **Status:** Deferred / backlog — not authorized for implementation
- **Requested:** 2026-12-31 by owner
- **Priority:** Decide at a future strategic checkpoint; do not interrupt the current foundation proof
- **Area:** Agent factory / portability / Infrastructure as Code
- **Dependencies:** Proven core factory, IaC/recovery acceptance and authenticated role handoff. Separate owner decision on extraction/packaging, implementation scope and sequencing.

## Desired outcome

Make the agent factory a reusable infrastructure layer independent from the SOFTIFY commerce application. A new approved server/project should be able to instantiate the same reviewed orchestration capabilities without copying undocumented server setup, duplicating code or importing SOFTIFY business-specific assumptions.

## Candidate design

- Define a versioned factory core with configurable agent roles, provider adapters, task/approval/report contracts, dispatcher, queue/recovery, isolation, budget/time limits and observability.
- Parameterize project-specific repository, instructions, allowed tools, workflows, communication channels and deployment/environment configuration through validated interfaces. Keep control plane, agent runtime and product code logically separate.
- Reuse IaC/bootstrap, dependency pinning, health checks, upgrades, migrations and recovery tests. Provide a minimal synthetic reference project and documented clean-environment validation.
- Instantiate new identities, credentials, authorization policies, state, budgets and data boundaries per project/environment. Never clone credentials, private session histories, customer data, authorization markers or live queue state into another project. Migration/restoration of existing state is a separate approved operation.
- Keep the present single repository during the current stage. Evaluate a versioned package, reusable template or separate repository only when implementing this feature and after owner approval; no premature extraction.
- Apply existing public-safe reporting, privacy, least-privilege, cost-per-accepted-task and independent verification rules.

## Future acceptance

Recreate the versioned factory in a separate clean authorized environment and connect it to an independent synthetic project. Prove isolated role identities, trusted dispatch, parallel bounded synthetic work, independent verification, reporting, restart/recovery and no cross-project state or credential leakage. Demonstrate updating the reusable layer without copying or altering unrelated application code. Record deployment effort, operating cost and remaining manual steps.

This request is a design goal, not permission to provision a server, change repository structure, install software, add credentials or spend funds now.
