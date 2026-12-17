#!/usr/bin/env python3
"""Verify the digest and basic invariants of a CP8 AIMS11 receipt profile.

The serializer is intentionally restricted to the profile's data model:
ASCII object keys, no floats, safe integers only, and valid Unicode scalar
strings. For a general-purpose implementation, use a vetted RFC 8785 JCS
library and validate against the accompanying Draft 2020-12 JSON Schema.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

HEX64 = re.compile(r"^[a-f0-9]{64}$")
SAFE_INTEGER = 9_007_199_254_740_991
REQUIRED = {
    "schema_version", "event_id", "event_type", "agent_identity",
    "delegated_subject", "resource", "decision", "timestamp",
    "correlation_id", "posture", "remediation",
    "producer_authentication", "receipt_sequence",
    "previous_receipt_sha256", "receipt_sha256", "integrity_proof",
}


def check_profile_value(value: Any, path: str = "$") -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, int):
        if abs(value) > SAFE_INTEGER:
            raise ValueError(f"{path}: integer outside JCS safe-integer profile")
        return
    if isinstance(value, float):
        raise ValueError(f"{path}: floating-point values are not permitted")
    if isinstance(value, str):
        if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
            raise ValueError(f"{path}: unpaired surrogate is not permitted")
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            check_profile_value(item, f"{path}[{i}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or not key.isascii():
                raise ValueError(f"{path}: object property names must be ASCII")
            check_profile_value(item, f"{path}.{key}")
        return
    raise ValueError(f"{path}: unsupported JSON value type")


def canonical_bytes(body: dict[str, Any]) -> bytes:
    check_profile_value(body)
    return json.dumps(
        body, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")


def verify_receipt(receipt: dict[str, Any]) -> tuple[bool, str, str]:
    missing = REQUIRED - set(receipt)
    if missing:
        return False, "MISSING_FIELDS:" + ",".join(sorted(missing)), ""
    if receipt.get("schema_version") != "cp8-aims11-receipt-v1":
        return False, "UNSUPPORTED_SCHEMA_VERSION", ""
    if receipt.get("event_type") not in {"authorization_decision", "remediation"}:
        return False, "INVALID_EVENT_TYPE", ""
    if receipt.get("event_type") == "authorization_decision":
        if not isinstance(receipt.get("decision"), dict) or receipt.get("remediation") is not None:
            return False, "INVALID_DECISION_EVENT_SHAPE", ""
    if receipt.get("event_type") == "remediation":
        if receipt.get("decision") is not None or not isinstance(receipt.get("remediation"), dict):
            return False, "INVALID_REMEDIATION_EVENT_SHAPE", ""
    seq = receipt.get("receipt_sequence")
    prev = receipt.get("previous_receipt_sha256")
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 1 or seq > SAFE_INTEGER:
        return False, "INVALID_RECEIPT_SEQUENCE", ""
    if seq == 1 and prev is not None:
        return False, "GENESIS_PREVIOUS_HASH_MUST_BE_NULL", ""
    if seq > 1 and (not isinstance(prev, str) or not HEX64.fullmatch(prev)):
        return False, "NON_GENESIS_PREVIOUS_HASH_REQUIRED", ""
    auth = receipt.get("producer_authentication")
    proof = receipt.get("integrity_proof")
    if not isinstance(auth, dict) or auth.get("mode") not in {"SIGNED", "UNSIGNED", "UNKNOWN"}:
        return False, "INVALID_PRODUCER_AUTHENTICATION", ""
    if auth.get("mode") == "SIGNED":
        if not isinstance(auth.get("signing_key_id"), str) or not isinstance(proof, dict) or proof.get("kind") != "DETACHED_SIGNATURE":
            return False, "SIGNED_MODE_REQUIRES_KEY_AND_DETACHED_SIGNATURE", ""
    if auth.get("mode") == "UNSIGNED" and auth.get("signing_key_id") is not None:
        return False, "UNSIGNED_MODE_MUST_NOT_NAME_SIGNING_KEY", ""
    claimed = receipt.get("receipt_sha256")
    if not isinstance(claimed, str) or not HEX64.fullmatch(claimed):
        return False, "INVALID_RECEIPT_SHA256", ""
    if isinstance(proof, dict) and proof.get("proof_digest") != claimed:
        return False, "INTEGRITY_PROOF_DIGEST_MISMATCH", ""
    body = dict(receipt)
    del body["receipt_sha256"]
    body.pop("integrity_proof", None)
    try:
        actual = hashlib.sha256(canonical_bytes(body)).hexdigest()
    except (TypeError, ValueError) as exc:
        return False, f"CANONICALIZATION_ERROR:{exc}", ""
    if actual != claimed:
        return False, "DIGEST_MISMATCH", actual
    if proof is None:
        return False, "HOLD_NO_INTEGRITY_PROOF", actual
    return False, "HOLD_PROOF_NOT_VERIFIED", actual


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, help="receipt JSON file")
    args = parser.parse_args()
    try:
        data = json.loads(args.receipt.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: INPUT_ERROR: {exc}")
        return 2
    if not isinstance(data, dict):
        print("FAIL: TOP_LEVEL_MUST_BE_OBJECT")
        return 2
    ok, status, digest = verify_receipt(data)
    print(f"{'PASS' if ok else 'FAIL'}: {status}")
    if digest:
        print(f"computed_sha256: {digest}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
