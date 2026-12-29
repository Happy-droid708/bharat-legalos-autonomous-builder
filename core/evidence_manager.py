from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List

from .evidence_store import SQLiteEvidenceStore


class EvidenceValidationError(ValueError):
    """Raised when a research evidence record is missing required provenance fields."""


REQUIRED_FIELDS = (
    "research_id", "topic", "source_name", "source_url",
    "retrieval_date", "key_finding", "confidence",
)


class EvidenceManager:
    """Evidence validation, deduplication, conflicts and freshness over SQLite or memory."""

    def __init__(self, max_age_days: int = 90, database: str | Path | None = None) -> None:
        self.max_age_days = max_age_days
        self._store = SQLiteEvidenceStore(database) if database is not None else None
        self._memory: List[Dict[str, Any]] = []

    @property
    def records(self) -> List[Dict[str, Any]]:
        return self._store.list_records() if self._store else list(self._memory)

    def add_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        for field_name in REQUIRED_FIELDS:
            if not str(record.get(field_name, "")).strip():
                raise EvidenceValidationError(f"Missing required evidence field: {field_name}")
        try:
            datetime.fromisoformat(str(record["retrieval_date"]))
        except ValueError as exc:
            raise EvidenceValidationError("retrieval_date must be an ISO-8601 date or datetime") from exc

        if self._store:
            try:
                return self._store.add(record)
            except ValueError as exc:
                raise EvidenceValidationError(str(exc)) from exc

        norm_url = record["source_url"].strip().rstrip("/").lower()
        norm_finding = " ".join(record["key_finding"].lower().split())
        for existing in self._memory:
            if existing["research_id"] == record["research_id"]:
                raise EvidenceValidationError(f"Duplicate research_id: {record['research_id']}")
            if (existing["source_url"].strip().rstrip("/").lower() == norm_url and
                    " ".join(existing["key_finding"].lower().split()) == norm_finding):
                return {"status": "DUPLICATE_SKIPPED", "research_id": existing["research_id"]}
        self._memory.append(dict(record))
        return {"status": "ADDED", "research_id": record["research_id"]}

    def detect_conflicts(self) -> List[Dict[str, Any]]:
        by_topic: Dict[str, List[Dict[str, Any]]] = {}
        for rec in self.records:
            by_topic.setdefault(rec["topic"].strip().lower(), []).append(rec)
        conflicts = []
        for topic, recs in by_topic.items():
            stances = {str(r.get("stance", "")).strip().lower() for r in recs if r.get("stance")}
            if len(stances) > 1:
                conflicts.append({"topic": topic, "stances": sorted(stances),
                                  "research_ids": [r["research_id"] for r in recs]})
        return conflicts

    def find_stale_records(self, as_of: date | None = None) -> List[str]:
        ref = as_of or date.today()
        stale = []
        for rec in self.records:
            ret = datetime.fromisoformat(rec["retrieval_date"]).date()
            if (ref - ret).days > self.max_age_days:
                stale.append(rec["research_id"])
        return stale

    def close(self) -> None:
        if self._store:
            self._store.close()
