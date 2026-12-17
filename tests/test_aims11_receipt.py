import copy
import json
import unittest
from pathlib import Path

from scripts.verify_aims11_receipt import verify_receipt

FIXTURE = Path(__file__).parent / "fixtures" / "aims11-receipt-valid.json"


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

    def test_non_genesis_requires_previous_hash(self):
        altered = copy.deepcopy(self.receipt)
        altered["receipt_sequence"] = 2
        altered["previous_receipt_sha256"] = None
        ok, status, _ = verify_receipt(altered)
        self.assertFalse(ok)
        self.assertEqual(status, "NON_GENESIS_PREVIOUS_HASH_REQUIRED")


if __name__ == "__main__":
    unittest.main()
