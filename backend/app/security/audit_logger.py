import hashlib
import json
import time
from typing import List, Dict, Optional

class AuditLogger:
    """
    Cryptographic Tamper-Evident Hash-Chained Audit Trail (RFC 6962 / Bitcoin style block header chaining).
    Every critical action (Question ingest, Solver execution, Key split, T-40 release, Set B emergency trigger)
    is recorded with:
      hash_i = SHA-256(prev_hash + timestamp + actor + action + payload_hash)
    If any record is altered, deleted, or inserted out of order, the entire chain verification fails!
    """

    def __init__(self):
        self.chain: List[Dict] = []
        # Genesis block
        genesis_entry = {
            "index": 0,
            "timestamp": "2026-11-20T10:00:00Z",
            "actor": "SYSTEM_GENESIS",
            "role": "SYSTEM",
            "action": "AUDIT_CHAIN_INITIALIZED",
            "details": {"message": "PrashnaKavach Hash-Chained Audit System Initialized"},
            "prev_hash": "0" * 64,
            "hash": ""
        }
        genesis_entry["hash"] = self._compute_hash(genesis_entry, "0" * 64)
        self.chain.append(genesis_entry)

    def _compute_hash(self, entry: Dict, prev_hash: str) -> str:
        payload_canonical = json.dumps(entry.get("details", {}), sort_keys=True, separators=(",", ":"))
        raw_str = f"{entry['index']}|{prev_hash}|{entry['timestamp']}|{entry['actor']}|{entry['action']}|{payload_canonical}"
        return hashlib.sha256(raw_str.encode("utf-8")).hexdigest()

    def log(self, actor: str, role: str, action: str, details: Dict) -> Dict:
        prev_entry = self.chain[-1]
        new_index = len(self.chain)
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        
        entry = {
            "index": new_index,
            "timestamp": timestamp,
            "actor": actor,
            "role": role,
            "action": action,
            "details": details,
            "prev_hash": prev_entry["hash"],
            "hash": ""
        }
        entry["hash"] = self._compute_hash(entry, prev_entry["hash"])
        self.chain.append(entry)
        return entry

    def verify_integrity(self) -> Dict:
        """
        Validates entire audit trail from genesis to latest block.
        Returns validation status and report.
        """
        if not self.chain:
            return {"valid": False, "error": "Chain is empty"}
        
        # Verify genesis
        if self.chain[0]["prev_hash"] != "0" * 64:
            return {"valid": False, "error": "Invalid genesis block prev_hash", "tampered_index": 0}

        for i in range(1, len(self.chain)):
            current = self.chain[i]
            prev = self.chain[i - 1]
            
            # Check link to previous hash
            if current["prev_hash"] != prev["hash"]:
                return {
                    "valid": False,
                    "error": f"Broken chain link at block {i}: expected {prev['hash']}, got {current['prev_hash']}",
                    "tampered_index": i
                }
            
            # Recompute and verify current hash
            expected_hash = self._compute_hash(current, current["prev_hash"])
            if current["hash"] != expected_hash:
                return {
                    "valid": False,
                    "error": f"Tampered block content at {i}: hash mismatch",
                    "tampered_index": i
                }

        return {
            "valid": True,
            "total_blocks": len(self.chain),
            "latest_hash": self.chain[-1]["hash"],
            "message": "Audit chain cryptographic integrity verified. Zero tampering detected."
        }

    def get_logs(self, limit: int = 50) -> List[Dict]:
        return list(reversed(self.chain[-limit:]))

# Global audit logger
audit_logger = AuditLogger()
