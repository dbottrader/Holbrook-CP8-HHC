Subject: CP8 implementation note: separating producer audit events from consumer verification

Hello WIMSE,

I have been reviewing AIMS -01, Section 11, alongside the current individual audit/evidence-format drafts.

I recognize the current AIMS discussion includes audit capture coverage/source dependence (PR #188) and whether tamper-evident logs should be a normative requirement (issue #161). My narrower implementation question is whether it is useful to keep the producer's event-time assertion separate from later consumer verification observations.

The producer record can preserve the event-time facts: authenticated agent identifier, delegated subject when present, resource/tool, requested action and authorization decision, timestamp and request/transaction correlation identifier, posture/risk state, and any remediation event and cause.

A later verifier has a different role and timestamp. Its replay result (PASS, FAIL, or HOLD), checks performed, verifier identity, and evidence references can be stored as a separate record linked to the producer receipt digest. That avoids rewriting the producer's event when another verifier reaches a different conclusion.

CP8/ASIN-HHC has existing provenance and signature-verification components, but I do not claim that the current repository already satisfies all seven AIMS fields or implements the formats in the related drafts. I have prepared an E1 proposal and a field-by-field gap assessment here:

- https://github.com/dbottrader/Holbrook-CP8-HHC/tree/work/aims11-mapping-2026-12-16
- Proposed schema: specs/aims11-cp8-receipt.schema.json
- Mapping and current limitations: docs/AIMS11_CP8_MAPPING.md

For comparison, the revisions checked on 2026-12-16 were Gilda -04 (`draft-gilda-audit-agent-audit-record-04`), Thaha & Shamsudeen -05 (`draft-thaha-wimse-agent-evidence-binding-05`), Zambo -02 (`draft-zambo-aer1-wimse-mapping-02`), and Munoz -02 (`draft-munoz-wimse-authorization-evidence-02`). These are individual Internet-Draft proposals, not adopted standards; CP8 does not claim to implement their respective formats or demonstrate interoperability. Please check Datatracker for newer revisions before relying on these version numbers.

The proposed schema is an implementation experiment, not an IETF-defined format or a claim of AIMS compliance. Its included sample is deliberately digest-only (no detached signature or external integrity anchor), so it is not itself tamper-evident evidence. I would appreciate feedback on the field mapping, JCS/hash contract, and whether a separate consumer-verification record is a useful interoperability boundary.

Regards,
Dennis M. Christie
GitHub: @dbottrader
ASIN-HHC / CP8
