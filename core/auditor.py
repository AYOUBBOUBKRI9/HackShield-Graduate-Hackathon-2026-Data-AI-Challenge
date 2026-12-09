import json
import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from core.config import BASE_DIR


class Auditor:

    _lock = Lock()

    def __init__(self):

        self.log_path = (
            BASE_DIR / "results" / "audit_log.jsonl"
        )

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    @staticmethod
    def calculate_hash(record):

        content = json.dumps(
            record,
            sort_keys=True,
            ensure_ascii=False
        )

        return hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

    def log(self, result):

        decision = result.get("decision", {})
        store = result.get("evidence_store", {})

        record = {
            "audit_id": str(uuid.uuid4()),

            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "claim_id": decision.get(
                "claim_id",
                store.get(
                    "claim_id",
                    result.get("claim_id")
                )
            ),

            "status": result.get("status"),

            "decision": decision.get("decision"),

            "route": decision.get("route"),

            "fraud_score": decision.get(
                "fraud_score"
            ),

            "fraud_risk": decision.get(
                "fraud_risk"
            ),

            "eligible_amount_eur": decision.get(
                "eligible_amount_eur"
            ),

            "confidence": decision.get(
                "confidence"
            ),

            "citations": decision.get(
                "citations", []
            ),

            "evidence_count": len(
                store.get("evidences", [])
            ),

            "validation": result.get(
                "validation", {}
            ),

            "errors": result.get("errors", []),

            "timings": result.get("timings", {}),

            "latency_seconds": result.get(
                "latency_seconds"
            )
        }

        record["integrity_hash"] = (
            self.calculate_hash(record)
        )

        with self._lock:

            with self.log_path.open(
                "a", encoding="utf-8"
            ) as file:

                file.write(
                    json.dumps(
                        record,
                        ensure_ascii=False
                    ) + "\n"
                )

        return record

    def read_logs(self):

        if not self.log_path.exists():
            return []

        with self._lock:

            with self.log_path.open(
                "r", encoding="utf-8"
            ) as file:

                return [
                    json.loads(line)
                    for line in file
                    if line.strip()
                ]

    def verify_integrity(self, record):

        data = record.copy()

        expected_hash = data.pop(
            "integrity_hash", None
        )

        return (
            expected_hash is not None
            and expected_hash
            == self.calculate_hash(data)
        )