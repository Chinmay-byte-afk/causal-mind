"""Transactional local store of summarized investigations."""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any, Iterator


class IncidentHistory:
    """SQLite history for the single-user local demo.

    This is durable local storage, not a multi-tenant audit system. Deployment
    authentication, retention and access controls remain application concerns.
    """

    def __init__(self, path: Path):
        self.path = Path(path)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA busy_timeout=10000")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS investigations (
                    incident_id TEXT PRIMARY KEY,
                    component TEXT NOT NULL,
                    status TEXT NOT NULL,
                    root_cause TEXT,
                    confidence_score INTEGER NOT NULL,
                    recorded_at TEXT NOT NULL
                )
            """)
            connection.execute("CREATE INDEX IF NOT EXISTS investigations_component_idx ON investigations(component)")
            connection.commit()
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _entry(row: sqlite3.Row) -> dict[str, Any]:
        return {key: row[key] for key in
                ("incident_id", "component", "status", "root_cause", "confidence_score", "recorded_at")}

    def all(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute("SELECT * FROM investigations ORDER BY rowid").fetchall()
        return [self._entry(row) for row in rows]

    def record(self, report: dict[str, Any]) -> dict[str, Any]:
        root = report.get("root_cause")
        entry = {
            "incident_id": report["incident_id"],
            "component": report["signal"]["component"],
            "status": report["status"],
            "root_cause": root["component"] if root else None,
            "confidence_score": report["confidence_score"],
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._connection() as connection:
            connection.execute("""
                INSERT INTO investigations
                    (incident_id, component, status, root_cause, confidence_score, recorded_at)
                VALUES (:incident_id, :component, :status, :root_cause, :confidence_score, :recorded_at)
                ON CONFLICT(incident_id) DO UPDATE SET
                    component=excluded.component,
                    status=excluded.status,
                    root_cause=excluded.root_cause,
                    confidence_score=excluded.confidence_score,
                    recorded_at=excluded.recorded_at
            """, entry)
        return entry

    def for_component(self, component: str) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute("SELECT * FROM investigations WHERE component = ? ORDER BY rowid",
                                      (component,)).fetchall()
        return [self._entry(row) for row in rows]
