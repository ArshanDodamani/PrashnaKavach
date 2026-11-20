import random
import secrets
from typing import List, Tuple

# Prime field for Shamir's Secret Sharing (256-bit prime just above 2^256)
# Standard safe prime for cryptographic threshold sharing
PRIME = 2**256 - 189

def _eval_poly(poly: List[int], x: int, p: int) -> int:
    """Evaluate polynomial at x modulo p using Horner's rule."""
    result = 0
    for coeff in reversed(poly):
        result = (result * x + coeff) % p
    return result

def _mod_inverse(a: int, p: int) -> int:
    """Compute modular multiplicative inverse using extended Euclidean algorithm."""
    return pow(a, p - 2, p)

class ShamirSecretSharing:
    """
    Shamir's (k, n) Threshold Secret Sharing scheme (CACM 1979).
    Splits the question paper release key into n shares such that
    any k shares can reconstruct the key, but k-1 shares reveal zero information.
    
    Default setup for PrashnaKavach:
    (2-of-3 threshold):
      Share 1: System Time-Lock Release Vault
      Share 2: Exam Controller / University Authority
      Share 3: College Exam Dean / CoE
    """

    @staticmethod
    def split_secret(secret_int: int, threshold_k: int = 2, total_n: int = 3) -> List[Tuple[int, int]]:
        if threshold_k > total_n:
            raise ValueError("Threshold k cannot exceed total shares n")
        if secret_int >= PRIME:
            raise ValueError("Secret too large for prime field")
        
        # Coefficients: a0 is secret, a1...a_{k-1} are random
        poly = [secret_int] + [secrets.randbelow(PRIME - 1) + 1 for _ in range(threshold_k - 1)]
        
        shares = []
        for x in range(1, total_n + 1):
            y = _eval_poly(poly, x, PRIME)
            shares.append((x, y))
        return shares

    @staticmethod
    def split_secret_hex(secret_hex: str, threshold_k: int = 2, total_n: int = 3) -> List[dict]:
        secret_int = int(secret_hex, 16)
        shares = ShamirSecretSharing.split_secret(secret_int, threshold_k, total_n)
        return [{"x": s[0], "share_hex": hex(s[1])[2:]} for s in shares]

    @staticmethod
    def recover_secret(shares: List[Tuple[int, int]]) -> int:
        """
        Reconstruct the secret using Lagrange polynomial interpolation at x=0.
        f(0) = sum( y_j * prod( (0 - x_m)/(x_j - x_m) ) )
        """
        k = len(shares)
        secret = 0
        
        for j in range(k):
            xj, yj = shares[j]
            numerator = 1
            denominator = 1
            for m in range(k):
                if m == j:
                    continue
                xm, _ = shares[m]
                numerator = (numerator * (-xm)) % PRIME
                denominator = (denominator * (xj - xm)) % PRIME
            
            lagrange_coeff = (numerator * _mod_inverse(denominator, PRIME)) % PRIME
            secret = (secret + yj * lagrange_coeff) % PRIME
            
        return secret

    @staticmethod
    def recover_secret_hex(share_dicts: List[dict]) -> str:
        shares = [(d["x"], int(d["share_hex"], 16)) for d in share_dicts]
        secret_int = ShamirSecretSharing.recover_secret(shares)
        h = hex(secret_int)[2:]
        if len(h) % 2 != 0:
            h = "0" + h
        return h
