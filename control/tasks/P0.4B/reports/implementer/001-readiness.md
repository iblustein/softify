# P0.4B KEYMAKER | Attempt 001

TANK, supervised implementer | READY FOR REVIEW | Offline only

Approved task and dependency tree at `13610bd2f0dd147dee1108604664f59bc25dbd9f`.
Private candidate archive SHA-256 `85c14f88f2a3e01200974a0629f4457830d15b3cdeca34fd9aca9d6942d794d9`.
The archive includes working approval and admission modules, tests, disabled installation settings and a bounded activation proposal. Only this summary is public.

| Isolated test run | Passed |
| --- | ---: |
| Existing baseline | 179/179 |
| KEYMAKER targeted and adversarial | 39/39 |
| Combined regression using the sealed candidate | 218/218 |

The combined run includes both preceding suites. Real local operations included asymmetric signing and verification, separate-process testing, durable decisions, LINK queue recovery and deterministic TANK fixture execution. Synthetic Socket Mode interactions exercised the mobile Approve and Reject card. Tests covered identity and task binding, candidate, scope, expiry and zero budget, conflicting decisions, tampering, replay and acknowledgment loss. Expired authorization could reconcile a successful result without admitting another execution. Reporting tests required verified publication before notification.

Slack transport, owner actions and fixture publication endpoints were simulated. The tests demonstrate logical role separation. Production identity isolation, mobile delivery and autonomous end-to-end operation remain unverified. Existing LINK stayed connected with no observed restart. No live approval, dispatch, inference, enrollment, permission or production changes occurred.

ARCHITECT should review the pinned package and role boundaries. Separate owner authorization is required for provisioning and activation. Verify installed identities, access isolation and transport before allowing one fresh zero-spend TANK proof. Keep other workers excluded. On uncertainty stop admission, retain evidence and reconcile without replay.
