# P0.4B — KEYMAKER: mobile owner approval, offline readiness

Date: 2026-12-31. Owner approved this bounded offline implementation increment in the coordinator conversation.

## Decision
P0.4A offline adapter readiness is accepted on the reported 179/179 checks and coordinator review of the immutable report and candidate; autonomous operation has not been established. Preserve previous test evidence. The next objective is a mobile-friendly approval workflow and preparation for one independently authorized deterministic TANK task, without relying on an open local IDE.

## Approved deliverables
- Implement a minimal owner approval workflow (KEYMAKER, a deterministic component), reusing the existing orchestration and reporting contracts.
- Validate authorization, scope binding, role isolation, rejection, non-duplication, recovery, and report ordering in an isolated test environment with synthetic data.
- Record baseline and post-change test results, identify simulated versus actual behavior, and prepare inert installation templates and a bounded activation proposal. Avoid a documentation-only cycle.
- Publish only sanitized, public-safe summaries and approved non-sensitive artifacts. Keep operational configuration, detailed security design, private evidence and credentials in protected storage.

Scope: offline development, isolated tests and inert staging only. No live dispatch, provider calls, model spend, credential or permission changes, service activation, production changes, product deployment or new infrastructure. The next zero-spend live demonstration requires separate authorization. This public document is not runtime execution authority.

Report: `control/tasks/P0.4B/reports/implementer/001-readiness.md`. Include exact candidate revision, test counts, limitations and remaining decisions. Verify immutable readback, send the standard private completion notification and stop for ARCHITECT review.
