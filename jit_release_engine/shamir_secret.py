"""Shamir's Secret Sharing (k-of-n threshold) over GF(p) for T-40 key recovery."""

import secrets
from typing import Dict, List


class ShamirSecretSharing:
    """Splits and reconstructs 128-bit hex release keys using polynomial interpolation."""

    PRIME = 2**130 - 5

    @classmethod
    def _eval_poly(cls, coeffs: List[int], x: int) -> int:
        result = 0
        for coeff in reversed(coeffs):
            result = (result * x + coeff) % cls.PRIME
        return result

    @classmethod
    def _extended_gcd(cls, a: int, b: int):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = cls._extended_gcd(b % a, a)
        return gcd, y1 - (b // a) * x1, x1

    @classmethod
    def _mod_inverse(cls, a: int) -> int:
        _, x, _ = cls._extended_gcd(a % cls.PRIME, cls.PRIME)
        return x % cls.PRIME

    @classmethod
    def split_secret_hex(
        cls, secret_hex: str, threshold_k: int = 2, total_n: int = 3
    ) -> List[Dict]:
        secret_int = int(secret_hex, 16)
        if secret_int >= cls.PRIME:
            secret_int = secret_int % cls.PRIME

        coeffs = [secret_int] + [
            secrets.randbelow(cls.PRIME) for _ in range(threshold_k - 1)
        ]

        shares = []
        for x in range(1, total_n + 1):
            y = cls._eval_poly(coeffs, x)
            shares.append({"x": x, "share_hex": hex(y)})
        return shares

    @classmethod
    def recover_secret_hex(
        cls, shares: List[Dict], expected_length: int = 32
    ) -> str:
        if len(shares) < 2:
            raise ValueError("At least 2 shares are required to reconstruct the secret.")

        xs = [s["x"] for s in shares]
        ys = [int(s["share_hex"], 16) for s in shares]

        secret = 0
        k = len(shares)
        for i in range(k):
            num = 1
            den = 1
            for j in range(k):
                if i != j:
                    num = (num * (-xs[j])) % cls.PRIME
                    den = (den * (xs[i] - xs[j])) % cls.PRIME
            lagrange_poly = (num * cls._mod_inverse(den)) % cls.PRIME
            secret = (secret + ys[i] * lagrange_poly) % cls.PRIME

        return hex(secret)[2:].zfill(expected_length)
