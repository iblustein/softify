# P0.3C | Attempt 005 | Publication verification readiness

**PARTIAL — wait for the dedicated READY notice before the single independent wake.**

TANK, supervised IDE implementer with remote tools. LINK is a deterministic service.
Authorization `a00667b90e0ca473dc913a2a8914ca1a1591684f`. Candidate `e3cf7ab83eae7c5a718a963e47160789a385c06f`.
Approved report base `38de94d2b6cd0595952045cba34683cd8b2a95db`.

The original equality check failed on the actual distinct author and platform committer. The corrected verifier independently checks the authenticated reporter identity, platform committer and platform signer, valid provider signature evidence and provider-generated signing status on the same immutable commit. It retains the sole expected parent, exact added file, canonical bytes and final head checks. The create request supplies no identity or signature overrides. See GitHub's [bot signing guidance](https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification) and [Contents API](https://docs.github.com/en/rest/repos/contents).

| Isolated run | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| Baseline | 124 | 0 | 0 |
| Attempt 005 targeted | 33 | 0 | 0 |
| Full regression | 157 | 0 | 0 |
| Committed candidate under dedicated account | 157 | 0 | 0 |

Runs overlap. The initial new suite failed to import the absent implementation. Synthetic checks covered distinct and spoofed identities, missing or invalid signatures, parent, file, content and head mismatches, stale and duplicate events, uncertain writes, read-only recovery, conflicting results and ambiguous notification. External effects were simulated in these tests.

Live supervised checks reproduced the failed comparison and verified corrected provenance against the immutable prior report using authenticated REST and GraphQL reads. Its exact bytes and branch head matched. No prior publisher or completion delivery was invoked. The earlier conflict and evidence were preserved during handoff.

Preflight also verified the existing App grants, repository selection, protection rules, unused report destination, fresh manifest, origin binding, credential separation, Slack identity and local broker rejection. No new permissions, product changes, model calls or prior replay.

This report precedes listener activation. LINK must verify immutable readback before sending READY. Actual autonomous execution, internal and external publication verification, matching dedicated delivery and persistent healthy idle state remain pending. ARCHITECT supplies the sole independent wake and reviews acceptance without operator assistance.
