#!/usr/bin/env python3
"""
TBN Evidence Receipt Verifier — independently verify a signed CCTV evidence record.
Apache-2.0. (c) 2026 Hardin Enterprises Ltd.

Usage:
    python verify.py --receipt path/to/evidence.json --pubkey path/to/public_key.pem
"""
import argparse, json, base64, sys
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes, serialization


def verify(receipt_path: str, pubkey_path: str) -> bool:
    with open(receipt_path) as f:
        receipt = json.load(f)

    with open(pubkey_path, "rb") as f:
        public_key = serialization.load_pem_public_key(f.read())

    signature_b64 = receipt.get("signature")
    if not signature_b64:
        print("✗ No signature found in receipt.")
        return False

    # Reconstruct canonical payload (everything except signature fields)
    payload = {k: v for k, v in receipt.items() if k not in ("signature", "signature_alg")}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")

    try:
        signature_bytes = base64.b64decode(signature_b64)
        public_key.verify(
            signature_bytes,
            canonical,
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
            hashes.SHA256()
        )
        print(f"✓ Signature VALID — evidence receipt {receipt.get('evidence_id')} is authentic.")
        print(f"  Signed by: {receipt.get('witness')}")
        print(f"  Timestamp: {receipt.get('timestamp')}")
        print(f"  Location:  {receipt.get('location')}")
        print(f"  Assessment: {receipt.get('assessment')}")
        print(f"  Frame SHA-256: {receipt.get('frame_sha256', 'N/A')}")
        return True
    except Exception as e:
        print(f"✗ Signature INVALID — receipt may have been tampered with.")
        print(f"  Error: {e}")
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify a TBN Sentinel evidence receipt")
    parser.add_argument("--receipt", required=True, help="Path to evidence receipt JSON")
    parser.add_argument("--pubkey", required=True, help="Path to TBN public key PEM")
    args = parser.parse_args()
    ok = verify(args.receipt, args.pubkey)
    sys.exit(0 if ok else 1)
