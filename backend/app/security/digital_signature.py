import base64
import json
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.exceptions import InvalidSignature

class DigitalSignatureService:
    """
    Ed25519 Digital Signature service.
    Cryptographically signs finalized paper bundles (Set A & Set B) at T-60.
    At T-40, the Exam Dean's portal verifies the university's signature
    to guarantee that the question paper has not been tampered with in transit.
    """

    def __init__(self):
        # Generate persistent or in-memory university authority keypair
        self.private_key = ed25519.Ed25519PrivateKey.generate()
        self.public_key = self.private_key.public_key()

    def get_public_key_b64(self) -> str:
        raw_pub = self.public_key.public_bytes_raw()
        return base64.b64encode(raw_pub).decode("utf-8")

    def sign_bundle(self, bundle_data: dict) -> str:
        """
        Canonicalize JSON string and sign using Ed25519.
        Returns base64 encoded signature.
        """
        canonical_json = json.dumps(bundle_data, sort_keys=True, separators=(",", ":")).encode("utf-8")
        sig = self.private_key.sign(canonical_json)
        return base64.b64encode(sig).decode("utf-8")

    def verify_signature(self, bundle_data: dict, signature_b64: str) -> bool:
        """Verify signature with public key."""
        try:
            canonical_json = json.dumps(bundle_data, sort_keys=True, separators=(",", ":")).encode("utf-8")
            sig = base64.b64decode(signature_b64)
            self.public_key.verify(sig, canonical_json)
            return True
        except (InvalidSignature, Exception):
            return False

# Global signer instance
signature_service = DigitalSignatureService()
