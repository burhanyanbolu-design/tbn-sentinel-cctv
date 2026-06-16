# TBN Evidence Verifier (Apache-2.0)

Standalone tool to **independently verify** a TBN Sentinel CCTV evidence receipt.

No server access required. Anyone with the public key can confirm:
- The receipt was signed by TBN Sentinel
- The content has not been tampered with
- The timestamp and assessment are authentic

## Usage

```bash
pip install cryptography
python verify.py --receipt ../examples/sample-evidence.json --pubkey public_key.pem
```

Output:
```
✓ Signature VALID — evidence receipt tbn_ev_a1b2c3d4e5f67890 is authentic.
  Signed by: TBN Sentinel AI
  Timestamp: 2026-06-16T15:10:00+00:00
  Location: PICCADILLY CIRCUS
  Assessment: Person climbed perimeter fence at loading bay
  Frame SHA-256: abcdef1234...
```

## How it works

1. Loads the evidence receipt JSON
2. Reconstructs the canonical signing payload (all fields except `signature` and `signature_alg`)
3. Verifies the RSA-PSS-SHA256 signature against the TBN public key
4. Reports VALID or INVALID

## Public key

The TBN Sentinel public key is published at:
- https://tbn.hardinai.co.uk/api/signing/public-key
- Included in this repo as `public_key.pem` (placeholder — fetch live for production)

## Licence

Apache-2.0 — use freely in any system.
