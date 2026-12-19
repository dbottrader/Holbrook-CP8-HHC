# Skill: Deterministic Merkle Build & Verify

## Standing rule — verification never parks

STANDING INSTRUCTION (Dennis Christie, 2026-12-18): When a claim grades UNCONFIRMED or NOT ESTABLISHED, that is the STARTING POINT, not the end. Never park there. Do this instead: (1) name the specific evidence that would establish it; (2) go get that evidence from primary sources — the live pages at asin-hhc.org (status.json, ops.json, the public ledger), the files attached in this conversation, the GitHub repos under dbottrader; (3) recompute it yourself; (4) return with the grade the evidence supports — MATCH, STALE, WRONG, or NOT ESTABLISHED with the specific missing evidence named and where it would live. A bare "not established" with no dig behind it is a failed assignment. The record is the ground truth; your job is hostile verification that finishes, not caution that stops.

Full workflow: https://asin-hhc.org/seat-instructions · https://asin-hhc.org/pipeline

**Skill ID:** `skill-cp8-merkle-v1.0`
**Files:** `scripts/build-merkle.py` + `scripts/verify.py`

---

## build-merkle.py

Deterministically hashes all tracked files:
- Walks repo recursively
- Sorts files alphabetically
- Normalizes paths (\ → /)
- Excludes: `.git`, `__pycache__`, `node_modules`, `sha256-manifest.json`, `merkle-root.txt`
- INCLUDES `.github/workflows/` (CI is part of integrity surface)
- Computes SHA-256 per file
- Writes `sha256-manifest.json` + `merkle-root.txt` + `build-manifest.json`

## verify.py

Enforces integrity spine:
1. Reload manifest
2. Re-hash every file
3. Compare expected vs actual
4. Recompute Merkle root
5. Exit nonzero on mismatch
6. Print exact drift locations

## GitHub Actions Integration

```yaml
name: integrity
on: [push, pull_request]
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - run: python scripts/build-merkle.py
      - run: python scripts/verify.py
```

## Determinism Requirements

- `sort_keys=True` in JSON dump
- Binary file reads (no encoding drift)
- `.gitattributes`: `* text=auto eol=lf` + explicit per-type rules
- Canonical path separators
- File timestamps EXCLUDED from hash
- `.github/` INCLUDED in hash surface

---
*CP8 Protocol • ASIN-HHC Framework • Holbrook Distributed Lattice*
