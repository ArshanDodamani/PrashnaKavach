"""Ed25519 Digital Signature Service for sealed question paper bundles."""

import base64
import json
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519


class DigitalSignatureService:
    """Generates and verifies Ed25519 signatures over canonical JSON payloads."""

    def __init__(self) -> None:
        self._private_key = ed25519.Ed25519PrivateKey.generate()
        self._public_key = self._private_key.public_key()

    def get_public_key_b64(self) -> str:
        pub_bytes = self._public_key.public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        return base64.b64encode(pub_bytes).decode("utf-8")

    def sign_bundle(self, bundle_payload: dict) -> str:
        canonical_json = json.dumps(
            bundle_payload, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        signature = self._private_key.sign(canonical_json)
        return base64.b64encode(signature).decode("utf-8")

    def verify_signature(self, bundle_payload: dict, signature_b64: str) -> bool:
        try:
            canonical_json = json.dumps(
                bundle_payload, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
            sig_bytes = base64.b64decode(signature_b64)
            self._public_key.verify(sig_bytes, canonical_json)
            return True
        except (InvalidSignature, Exception):
            return False


signature_service = DigitalSignatureService()
