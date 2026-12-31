# P0.4C installation 002 | Independent verification | BLOCKED

TANK, supervised remote verifier, attempt 002. [Implementer report](https://github.com/iblustein/softify/blob/e5b2c242696274eebf0b453364346f8e4ceaed17/control/tasks/P0.4C/reports/implementer/install-002.md) reviewed against the host and [approved scope](https://github.com/iblustein/softify/blob/f29280809828ae2a8ba5afb29719e8d0fc1c4cdb/control/tasks/P0.4C/INSTALL-001-GO.md). The decision covers one bounded server-side session. Persistent standby is deferred. No wake authorized.

| Gate | Independent result |
| --- | --- |
| Relocation | PASS for protected review copy. SHA-256 `afdea8a35c5352551289357a222accabe97da6ed52540a761762c5cc196c2a89` compared with `bd59d4c7a78f7357986b6ab0ae39f0decfd6180a47b3cb969b00906695971a2b`. All 26 names match. 24 payloads are identical. The two remaining payloads match exactly after substituting only the runtime location and corresponding service declaration. |
| Service definitions | PASS. Four installed files matched the relocated archive byte for byte. Syntax verification passed. Effective units were static, inactive, without overrides or pending reload. The worker is restricted to local sockets and a private network. No new role processes, state directories or relocated runtime directory were observed. |
| Identities and isolation | PARTIAL. Four distinct non-login identities, scoped group membership and restricted top-level permissions confirmed. Password locks and installed role access checks still require privileged verification. The implementer's 49 tests, three exchanges and twelve access denials were not independently repeated. |
| Installed payload and rollback | BLOCKED. The review account cannot traverse the installed code and configuration directories. Noninteractive privileged access was unavailable. Direct inventory, installed archive, modules, SDK, nested permissions and release-gate absence remain unverified. Keep all four units inactive and preserve state. No rollback or activation was performed. |
| Preservation | PASS for observed invariants. Earlier sealed copies, retained full rehearsal output and original location identity, metadata and emptiness matched prior evidence. Existing LINK remained active with unchanged process and start evidence and zero restarts. One established TCP connection was observed under its account. This does not verify authenticated application connectivity. |
| Proof inputs | The template matched the [pinned fixture](https://github.com/iblustein/softify/blob/57a1acfd433bccca714a09af859e76f8ba61481f/control/tasks/P0.4C/fixture-001.json). The destination was absent at reports head `626beb4591be54f0d112dc8a7db4e7c353228ac4`. Host clock synchronization was reported. Recheck all three at release. |

## Required sequence

1. Obtain a privileged read-only attestation of the protected checks. Resolve any discrepancy before enrollment. The earlier 267-test rehearsal covers the previous package.
2. Complete dedicated private communication, owner identity, signing and repository-scoped publication enrollment. Verify credential isolation, exclusive listeners, publisher identity, destination protections and actual role separation.
3. Only after release approval, pin the relocated digest, fixture revision, current reports base, fresh nonce, expanded manifest and one authorization window of at most 300 seconds. Coordinate all four roles within that single session. Require fresh idle evidence before the independent coordinator wake and direct owner approval. No persistent standby is required.
4. On rejection, expiry or uncertainty, close admission. Stop only the new roles, withdraw the release gate, preserve evidence and reconcile without replay under separate approval.

No service activation, enrollment, dispatch, provider call or product change occurred during this review. Await ARCHITECT review.
