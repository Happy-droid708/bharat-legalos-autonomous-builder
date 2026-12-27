from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List


class EvidenceValidationError(ValueError):
    """Raised when a research evidence record is missing required provenance fields."""


REQUIRED_FIELDS = (
    "research_id",
    "topic",
    "source_name",
    "source_url",
    "retrieval_date",
    "key_finding",
    "confidence",
)


class EvidenceManager:
    """Manages verifiable research evidence, deduplication, conflict detection, and freshness."""

    def __init__(self, max_age_days: int = 90) -> None:
        self.max_age_days = max_age_days
        self.records: List[Dict[str, Any]] = []

    def add_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        for field_name in REQUIRED_FIELDS:
            if not str(record.get(field_name, "")).strip():
                raise EvidenceValidationError(f"Missing required evidence field: {field_name}")

        norm_url = record["source_url"].strip().rstrip("/").lower()
        norm_finding = " ".join(record["key_finding"].lower().split())
        for existing in self.records:
            if existing["research_id"] == record["research_id"]:
                raise EvidenceValidationError(f"Duplicate research_id: {record['research_id']}")
            ex_url = existing["source_url"].strip().rstrip("/").lower()
            ex_finding = " ".join(existing["key_finding"].lower().split())
            if ex_url == norm_url and ex_finding == norm_finding:
                return {"status": "DUPLICATE_SKIPPED", "research_id": existing["research_id"]}

        self.records.append(dict(record))
        return {"status": "ADDED", "research_id": record["research_id"]}

    def detect_conflicts(self) -> List[Dict[str, Any]]:
        """Detect records on the same topic that carry conflicting stances/effective dates."""
        by_topic: Dict[str, List[Dict[str, Any]]] = {}
        for rec in self.records:
            by_topic.setdefault(rec["topic"].strip().lower(), []).append(rec)

        conflicts: List[Dict[str, Any]] = []
        for topic, recs in by_topic.items():
            stances = {str(r.get("stance", "")).strip().lower() for r in recs if r.get("stance")}
            if len(stances) > 1:
                conflicts.append({
                    "topic": topic,
                    "stances": sorted(stances),
                    "research_ids": [r["research_id"] for r in recs],
                })
        return conflicts

    def find_stale_records(self, as_of: date | None = None) -> List[str]:
        ref = as_of or date.today()
        stale: List[str] = []
        for rec in self.records:
            ret = datetime.fromisoformat(rec["retrieval_date"]).date()
            if (ref - ret).days > self.max_age_days:
                stale.append(rec["research_id"])
        return stale
