from __future__ import annotations
import json, sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

class SQLiteEvidenceStore:
    """Durable SQLite evidence repository with transactional uniqueness and provenance."""
    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database != ":memory:": Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.database, timeout=15, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys=ON")
        if self.database != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA synchronous=FULL")
        self._conn.execute("""CREATE TABLE IF NOT EXISTS evidence_records (
            research_id TEXT PRIMARY KEY, source_url_normalized TEXT NOT NULL,
            finding_normalized TEXT NOT NULL, topic_normalized TEXT NOT NULL,
            payload_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(source_url_normalized, finding_normalized))""")
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_evidence_topic ON evidence_records(topic_normalized)")
        self._conn.commit()
    def add(self, record: Dict[str, Any]) -> Dict[str, Any]:
        rid=str(record["research_id"]); url=str(record["source_url"]).strip().rstrip("/").lower()
        finding=" ".join(str(record["key_finding"]).lower().split()); topic=str(record["topic"]).strip().lower()
        existing_id=self._conn.execute("SELECT research_id FROM evidence_records WHERE research_id=?",(rid,)).fetchone()
        if existing_id: raise ValueError(f"Duplicate research_id: {rid}")
        try:
            with self._conn:
                self._conn.execute("INSERT INTO evidence_records(research_id,source_url_normalized,finding_normalized,topic_normalized,payload_json) VALUES(?,?,?,?,?)",
                    (rid,url,finding,topic,json.dumps(record,sort_keys=True)))
            return {"status":"ADDED","research_id":rid}
        except sqlite3.IntegrityError as exc:
            row=self._conn.execute("SELECT research_id FROM evidence_records WHERE source_url_normalized=? AND finding_normalized=?",(url,finding)).fetchone()
            if row: return {"status":"DUPLICATE_SKIPPED","research_id":row["research_id"]}
            raise ValueError(f"Duplicate research_id: {rid}") from exc
    def list_records(self) -> List[Dict[str, Any]]:
        return [json.loads(r["payload_json"]) for r in self._conn.execute("SELECT payload_json FROM evidence_records ORDER BY created_at,research_id")]
    def get(self, research_id: str) -> Optional[Dict[str, Any]]:
        row=self._conn.execute("SELECT payload_json FROM evidence_records WHERE research_id=?",(research_id,)).fetchone()
        return json.loads(row["payload_json"]) if row else None
    def close(self) -> None: self._conn.close()
