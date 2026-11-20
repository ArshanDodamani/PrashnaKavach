import os
import json
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from app.core.config import settings

class EnvelopeEncryption:
    """
    Implements AES-256-GCM Envelope Encryption (NIST SP 800-38D).
    Every question is encrypted with a unique Data Encryption Key (DEK).
    The DEK is encrypted (wrapped) with the Key Encryption Key (KEK / KMS Master Key).
    Database administrators or raw SQL inspectors can never read question plaintext.
    """
    
    def __init__(self, master_key_hex: str = None):
        master_hex = master_key_hex or settings.MASTER_KMS_KEY_HEX
        self.master_kek = bytes.fromhex(master_hex)
        self.kek_aesgcm = AESGCM(self.master_kek)

    def encrypt_question(self, plaintext: str, associated_data: str = "question_data") -> dict:
        """
        1. Generates a fresh 256-bit DEK.
        2. Encrypts plaintext using DEK with AES-256-GCM.
        3. Wraps (encrypts) the DEK using Master KEK.
        Returns: {
            "ciphertext": b64_str,
            "nonce": b64_str,
            "wrapped_dek": b64_str,
            "dek_nonce": b64_str
        }
        """
        # 1. Fresh random DEK (32 bytes = 256 bits)
        dek = AESGCM.generate_key(bit_length=256)
        question_aesgcm = AESGCM(dek)
        
        # 2. Encrypt plaintext
        nonce = os.urandom(12) # 96-bit nonce for GCM
        aad = associated_data.encode("utf-8")
        raw_ciphertext = question_aesgcm.encrypt(nonce, plaintext.encode("utf-8"), aad)
        
        # 3. Wrap DEK with Master KEK
        dek_nonce = os.urandom(12)
        wrapped_dek = self.kek_aesgcm.encrypt(dek_nonce, dek, b"dek_wrapper")
        
        return {
            "ciphertext": base64.b64encode(raw_ciphertext).decode("utf-8"),
            "nonce": base64.b64encode(nonce).decode("utf-8"),
            "wrapped_dek": base64.b64encode(wrapped_dek).decode("utf-8"),
            "dek_nonce": base64.b64encode(dek_nonce).decode("utf-8")
        }

    def decrypt_question(self, encrypted_payload: dict, associated_data: str = "question_data") -> str:
        """
        1. Unwraps DEK using Master KEK.
        2. Decrypts ciphertext using unwrapped DEK.
        """
        wrapped_dek = base64.b64decode(encrypted_payload["wrapped_dek"])
        dek_nonce = base64.b64decode(encrypted_payload["dek_nonce"])
        
        # Unwrap DEK
        dek = self.kek_aesgcm.decrypt(dek_nonce, wrapped_dek, b"dek_wrapper")
        
        # Decrypt question text
        question_aesgcm = AESGCM(dek)
        ciphertext = base64.b64decode(encrypted_payload["ciphertext"])
        nonce = base64.b64decode(encrypted_payload["nonce"])
        aad = associated_data.encode("utf-8")
        
        plaintext_bytes = question_aesgcm.decrypt(nonce, ciphertext, aad)
        return plaintext_bytes.decode("utf-8")

# Singleton instance
envelope_crypto = EnvelopeEncryption()
