"""Tamper-evident SHA-256 hash-chained audit trail with canonical JSON."""

import hashlib
import json
import time
from typing import Dict, List, Optional


class AuditLogger:
    """Maintains an RFC 6962 style hash-chained log of release & security events."""

    def __init__(self) -> None:
        self.chain: List[Dict] = []
        genesis = {
            "index": 0,
            "timestamp": "2026-12-17T00:00:00Z",
            "actor": "SYSTEM_GENESIS",
            "role": "SYSTEM",
            "action": "AUDIT_CHAIN_INITIALIZED",
            "details": {"message": "Stage 05 JIT Release Audit Chain Initialized"},
            "prev_hash": "0" * 64,
            "hash": "",
        }
        genesis["hash"] = self._compute_hash(genesis, "0" * 64)
        self.chain.append(genesis)

    @staticmethod
    def _compute_hash(entry: Dict, prev_hash: str) -> str:
        payload_canonical = json.dumps(
            entry.get("details", {}), sort_keys=True, separators=(",", ":")
        )
        raw = (
            f"{entry['index']}|{prev_hash}|{entry['timestamp']}|"
            f"{entry['actor']}|{entry['action']}|{payload_canonical}"
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def log(self, actor: str, role: str, action: str, details: Dict) -> Dict:
        prev = self.chain[-1]
        entry = {
            "index": len(self.chain),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "actor": actor,
            "role": role,
            "action": action,
            "details": details,
            "prev_hash": prev["hash"],
            "hash": "",
        }
        entry["hash"] = self._compute_hash(entry, prev["hash"])
        self.chain.append(entry)
        return entry

    def verify_integrity(self, chain_override: Optional[List[Dict]] = None) -> Dict:
        chain = chain_override if chain_override is not None else self.chain
        if not chain:
            return {"valid": False, "error": "Chain is empty"}
        if chain[0]["prev_hash"] != "0" * 64:
            return {"valid": False, "error": "Invalid genesis prev_hash", "tampered_index": 0}
        if chain[0]["hash"] != self._compute_hash(chain[0], "0" * 64):
            return {
                "valid": False,
                "error": "Tampered block content at 0",
                "tampered_index": 0,
            }

        for i in range(1, len(chain)):
            curr = chain[i]
            prev = chain[i - 1]
            if curr["prev_hash"] != prev["hash"]:
                return {
                    "valid": False,
                    "error": f"Broken chain link at block {i}",
                    "tampered_index": i,
                }
            if curr["hash"] != self._compute_hash(curr, curr["prev_hash"]):
                return {
                    "valid": False,
                    "error": f"Tampered block content at {i}",
                    "tampered_index": i,
                }

        return {
            "valid": True,
            "total_blocks": len(chain),
            "latest_hash": chain[-1]["hash"],
            "message": "Audit chain cryptographic integrity verified.",
        }

    def get_logs(self) -> List[Dict]:
        return list(self.chain)


audit_logger = AuditLogger()
