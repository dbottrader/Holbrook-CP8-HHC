import copy
import json
import unittest
from pathlib import Path

from scripts.verify_aims11_receipt import verify_receipt

FIXTURE = Path(__file__).parent / "fixtures" / "aims11-receipt-digest-vector.json"


class AIMS11ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.receipt = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_reference_vector_passes(self):
        ok, status, digest = verify_receipt(self.receipt)
        self.assertTrue(ok, status)
        self.assertEqual(digest, self.receipt["receipt_sha256"])
        self.assertEqual(status, "PASS_DIGEST_ONLY")
        self.assertEqual(
            digest,
            "07e461ad03047c7993a95dfefe8c09bdf617a45ab5a5e7a45f166bae7fffa380",
        )

    def test_integrity_proof_envelope_is_outside_body_digest(self):
        altered = copy.deepcopy(self.receipt)
        altered["integrity_proof"] = {
            "kind": "TRANSPARENCY_LOG",
            "proof_reference": "urn:example:signature-envelope:1",
            "proof_digest": self.receipt["receipt_sha256"],
            "key_id": None,
        }
        ok, status, digest = verify_receipt(altered)
        self.assertTrue(ok, status)
        self.assertEqual(status, "DIGEST_PASS_PROOF_NOT_VERIFIED")
        self.assertEqual(digest, self.receipt["receipt_sha256"])

    def test_payload_tampering_fails(self):
        altered = copy.deepcopy(self.receipt)
        altered["decision"]["authorization_decision"] = "DENY"
        ok, status, _ = verify_receipt(altered)
        self.assertFalse(ok)
        self.assertEqual(status, "DIGEST_MISMATCH")

    def test_digest_tampering_fails(self):
        altered = copy.deepcopy(self.receipt)
        altered["receipt_sha256"] = "0" * 64
        ok, status, _ = verify_receipt(altered)
        self.assertFalse(ok)
        self.assertEqual(status, "DIGEST_MISMATCH")

    def test_missing_correlation_fails(self):
        altered = copy.deepcopy(self.receipt)
        del altered["correlation_id"]
        ok, status, _ = verify_receipt(altered)
        self.assertFalse(ok)
        self.assertTrue(status.startswith("MISSING_FIELDS:"))

    def test_signed_mode_requires_detached_signature_proof(self):
        altered = copy.deepcopy(self.receipt)
        altered["producer_authentication"] = {
            "mode": "SIGNED",
            "signing_key_id": "test-key-1",
        }
        ok, status, _ = verify_receipt(altered)
        self.assertFalse(ok)
        self.assertEqual(status, "SIGNED_MODE_REQUIRES_KEY_AND_DETACHED_SIGNATURE")

    def test_proof_digest_must_bind_receipt_digest(self):
        altered = copy.deepcopy(self.receipt)
        altered["integrity_proof"] = {
            "kind": "TRANSPARENCY_LOG",
            "proof_reference": "urn:example:log-entry:1",
            "proof_digest": "0" * 64,
            "key_id": None,
        }
        ok, status, _ = verify_receipt(altered)
        self.assertFalse(ok)
        self.assertEqual(status, "INTEGRITY_PROOF_DIGEST_MISMATCH")

    def test_non_genesis_requires_previous_hash(self):
        altered = copy.deepcopy(self.receipt)
        altered["receipt_sequence"] = 2
        altered["previous_receipt_sha256"] = None
        ok, status, _ = verify_receipt(altered)
        self.assertFalse(ok)
        self.assertEqual(status, "NON_GENESIS_PREVIOUS_HASH_REQUIRED")


if __name__ == "__main__":
    unittest.main()
