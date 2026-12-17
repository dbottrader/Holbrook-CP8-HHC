# CP8 / ASIN-HHC mapping to AIMS Section 11

**Assessment date:** 2026-12-16  
**Repository base inspected:** `cc9b81dba0bfb40f928afb7831516f2fa2b8dd49`  
**Status:** E1 implementation proposal; not an AIMS conformance declaration  
**Steward:** Dennis M. Christie / CP8

## Executive finding

CP8 has relevant provenance and verification building blocks, but the repository state inspected for this mapping does **not** demonstrate a complete AIMS Section 11 audit-record implementation. This document deliberately separates existing artifacts from proposed extensions.

AIMS §11 requires durable audit logs covering authorization decisions and subsequent remediations; tamper-evident records; seven minimum event fields; cross-participant correlation; and reconstruction of execution chains. AIMS does not prescribe a JSON schema, hash-chain layout, canonicalization algorithm, or verifier architecture. The schema in `specs/aims11-cp8-receipt.schema.json` is a CP8 proposal, not an IETF format.

## Field-by-field mapping

| AIMS §11 minimum | CP8 artifact inspected | Current evidence | Gap / next implementation step |
|---|---|---|---|
| Authenticated agent identifier | `docs/CP8_AGENT_IDENTITY.md`; `cp8-audit-packet.json` | CP8 identity records distinguish registry ID, UUID, platform label, and unsigned-key state. The audit-packet example has a generic `agent.id`. | No inspected AIMS event binds an authenticated WIMSE/SPIFFE identifier to a specific authorization decision. A CP8 registry ID or platform label is not a credential. Bind the authenticated identifier and its scheme. |
| Delegated subject, when present | No complete mapping in inspected receipt sample | Not demonstrated in the inspected runtime-bridge receipt. | Add optional subject identifier, subject type, and attribution method. Distinguish cryptographically bound delegation from asserted attribution. |
| Resource or tool accessed | `cp8-audit-packet.json` has `action.target`; DAR-P artifacts have generic bodies | Partial structural analogue only. | Record a stable resource identifier and resource type; tool name and contract version may be extensions. |
| Requested action and authorization decision | `cp8-audit-packet.json` has action type; no explicit allow/deny decision in the inspected sample | Not demonstrated. | Record requested action and explicit authorization outcome. Do not reuse evidence-tier labels as authorization decisions. |
| Timestamp and transaction/request correlation ID | Audit packet has timestamp and packet ID; sample runtime receipt has date | Partial. A packet ID is not automatically the transaction/request correlation ID. | Require a distinct correlation ID. Preserve event ID and optional chain sequence as separate extension fields. |
| Posture assessment or risk state influencing decision | Runtime bridge receipt labels the artifact E1; core docs use evidence tiers | Not demonstrated as a runtime posture/risk input to an authorization decision. | Record assessed/not-assessed/not-applicable explicitly, plus risk state, source, and observation time where available. Evidence maturity is not runtime posture. |
| Remediation/revocation event and cause | CP8 governance uses HOLD/REJECT gates in other workflows | Not demonstrated as an AIMS-linked remediation event in the inspected receipt sample. | Record remediation as its own linked event with action/status, cause, and related decision event ID. |

## Existing CP8 components: what they establish and what they do not

### `cp8-audit-packet.json`

This is a documented packet concept with identity, action, timestamp, provenance, and metadata. It is not yet a complete AIMS §11 record:

- Its example digest is a placeholder (`a1b2c3d4...`), not a verifiable SHA-256 value.
- Its pseudocode uses a non-existent `json.dumps(..., exclude=...)` argument and an undefined `sha256()` helper.
- The packet's `packet_id` does not replace the AIMS transaction/request correlation identifier.
- It does not define a separate authorization decision or a complete delegated-subject, posture, and remediation model.

Treat it as a legacy design note, not proof of conformance.

### `dar_p/gate_validator.py`

This is a real implementation component that validates DAR-P artifacts, verifies detached Ed25519 signatures over an `unsigned_body`, executes declared gates, and emits a validation result. Its canonicalizer is a constrained Python JSON serialization routine. The inspected implementation does not claim RFC 8785 JCS compatibility and does not by itself establish that an AIMS event contains all seven minimum fields.

It is reusable infrastructure, not an AIMS §11 conformance receipt.

### `receipts/2026-07-06-adajepa-asinhhccp8-runtime-bridge.json`

This receipt records an E1 architectural mapping, files/commits, and next promotion requirements. It is not an authorization audit event: it does not contain the seven §11 fields as a complete event.

### Provenance boundary

The public provenance record and Git history establish repository artifacts and their commit chronology. They do not establish that every described historical workflow was executed, independently reproduced, or accepted by an external standards body.

## Proposed CP8 receipt profile

The proposed schema is in `specs/aims11-cp8-receipt.schema.json`.

Design choices:

1. **Producer event is immutable.** The producer receipt contains only what the producer recorded at event time.
2. **Consumer verification is a separate linked record.** See `specs/aims11-cp8-verification.schema.json`. A later verifier cannot rewrite the producer's assertion.
3. **Authentication claim is not proof.** `producer_authentication.mode` records the producer's declared mode. A detached signature must be verified cryptographically against a trusted key and bound to the receipt digest; the word `SIGNED` alone proves nothing.
4. **Identity is not authority.** A CP8 registry identifier or handle is metadata. The authenticated identifier must be the identifier actually authenticated by the relying system.
5. **Decision is not evidence tier.** ALLOW/DENY/INDETERMINATE/NOT_EVALUATED are authorization outcomes. OBSERVED/TESTED/PROMOTED/HOLD are evidence-governance classifications and must not be conflated.
6. **Correlation is not sequence.** `correlation_id` identifies the request/transaction. `event_id` identifies this event. `receipt_sequence` and `previous_receipt_sha256` are optional CP8 chain extensions.
7. **Remediation is separately attributable.** A remediation event links to the earlier decision event and states its cause.

## Hash and replay contract

The proposed receipt digest is SHA-256 over the UTF-8 bytes of the canonical JSON representation of the producer event body with both `receipt_sha256` and the outer `integrity_proof` envelope omitted. The proof envelope is detached from the hashed event body so a signature or external anchor can bind the resulting digest without creating a circular hash.

For interoperable implementations, use RFC 8785 JSON Canonicalization Scheme (JCS), not merely an informal instruction to sort keys. This CP8 profile further restricts numeric values to integers in the IEEE-754 safe-integer range and uses fixed ASCII property names so the included reference implementation can be checked against the JCS data model. Do not add floating-point values without updating the canonicalization implementation and test vectors.

The digest-only test vector in `tests/fixtures/aims11-receipt-digest-vector.json` has this expected digest:

```
07e461ad03047c7993a95dfefe8c09bdf617a45ab5a5e7a45f166bae7fffa380
```

This digest is a test vector, not an existing production receipt or a claim that a live CP8 event has been emitted. Its `integrity_proof` is deliberately null, so it proves only that the body digest recomputes; it is not tamper-evident evidence and does not satisfy AIMS §11's tamper-evidence requirement.

A hash chain is an additional ordering/integrity aid. It does not establish authorship, trusted time, completeness, or authorization correctness. A deployment must attach and verify a detached signature, transparency-log inclusion proof, external timestamp, or independently controlled append-only-store proof. A null proof is a hard promotion HOLD. The reference verifier fails closed with `HOLD_NO_INTEGRITY_PROOF` or `HOLD_PROOF_NOT_VERIFIED`; it does not claim to validate the external proof.

## Verification-state separation

The writer receipt answers: **what did the producer record at the time of the event?**

The consumer verification record answers: **what did this verifier later check, when, and with what result?**

The consumer record references the producer receipt digest and is independently retained. It must not be inserted into the producer's hashed body. Multiple verifiers can therefore append distinct PASS/FAIL/HOLD observations without mutating the source event.

This separation does not make the producer record trustworthy by itself. Verifiers still need trusted identity/key material, a defined replay procedure, input lineage, and a way to assess whether the evidence is complete.

## Current WIMSE tracker context

The existing AIMS tracker already has adjacent work: [issue #161](https://github.com/ietf-wg-wimse/draft-ietf-wimse-aims/issues/161) debates whether the framework should normatively require tamper-evident audit logs, while [PR #188](https://github.com/ietf-wg-wimse/draft-ietf-wimse-aims/pull/188) addresses capture coverage and source dependence in audit records. The CP8 producer/consumer separation proposal is narrower and should be presented as complementary technical discussion, not as a duplicate issue or as a claim that those discussions are resolved.

## Related record-format work (status checked 2026-12-16)

These are proposals/Internet-Drafts, not four accepted standards. Versions and mechanisms change; compare the current revisions before citing them.

| Draft | Revision checked | Mechanism / scope | CP8 relationship |
|---|---|---|---|
| Gilda, *An Audit Record Format for AI Agent Authorization Decisions* | `draft-gilda-audit-agent-audit-record-04` | in-toto predicate in DSSE; records decision and observed effect, canonicalization and consistency checks. | Overlap in immutable producer evidence and independently checkable consistency. CP8 does not currently implement the Gilda predicate or DSSE envelope. |
| Thaha & Shamsudeen, *Evidence Binding for AI Agent Credentials* | `draft-thaha-wimse-agent-evidence-binding-05` | SCITT Agent Execution Evidence; binds workload credential to persistent agent/policy/evidence service and carries execution receipts. | Overlap in agent identity and evidence binding. CP8 does not currently implement this SCITT profile. |
| Zambo, *AER-1 Receipts as Audit Records for WIMSE AIMS* | `draft-zambo-aer1-wimse-mapping-02` | Maps AIMS minimum fields to AER-1 durable execution receipts. | Closest receipt-oriented comparison. Similarity is not interoperability; no AER-1 compatibility test has been run. |
| Munoz, *Signed Authorization-Evidence Records for AI Agent Actions Using WIMSE Workload Identity* | `draft-munoz-wimse-authorization-evidence-02` | Signed Permit and Closure Records; request-digest binding, SCITT and authorization-lineage evidence. | Overlap in decision evidence and linked event lifecycle. CP8 does not currently implement Permit/Closure or SCITT. |

Do not describe these drafts as accepted standards, endorsed formats, or mutually interoperable. Gilda's current draft identifier differs from the earlier WIMSE-prefixed title. Check Datatracker for the latest revision before external citation.

## Conformance status

**Current repository status: NOT DEMONSTRATED / HOLD.**

The inspected repository contains useful primitives and design notes, but no inspected production CP8 receipt demonstrates all seven AIMS fields, a complete tamper-evidence contract, authenticated identity binding, and an independently replayed authorization event.

The new schema, sample, and verifier are a proposed E1 profile plus local test scaffolding. They do not promote existing CP8 artifacts to E2/E3 and do not claim standards compliance.

## Promotion gates

- [ ] Validate the schema with at least two independent Draft 2020-12 validators.
- [ ] Run the reference verifier and all tests in CI.
- [ ] Add negative tests for altered payload, altered digest, malformed chain, and signature/key mismatch.
- [ ] Emit a real authorization-decision event from a CP8 runtime path.
- [ ] Emit a separate remediation event linked to a decision.
- [ ] Bind a real authenticated WIMSE/SPIFFE identifier; do not substitute CP8 display identity.
- [ ] Publish input lineage and a replay command.
- [ ] Have an unaffiliated implementer reproduce the digest and verify the event.
- [ ] Review key discovery, trusted time, retention, privacy, and log completeness.

Until these gates pass, keep the profile at E1 and promotion HOLD.

## Sources

- AIMS -01: https://datatracker.ietf.org/doc/html/draft-ietf-wimse-aims-01
- RFC 8785 (JCS): https://www.rfc-editor.org/rfc/rfc8785
- Gilda -04: https://datatracker.ietf.org/doc/html/draft-gilda-audit-agent-audit-record-04
- Thaha -05: https://datatracker.ietf.org/doc/html/draft-thaha-wimse-agent-evidence-binding-05
- Zambo -02: https://datatracker.ietf.org/doc/html/draft-zambo-aer1-wimse-mapping-02
- Munoz -02: https://datatracker.ietf.org/doc/html/draft-munoz-wimse-authorization-evidence-02
