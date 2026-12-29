"""SQLite-backed delivery ID deduplication."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from shipyard.settings import get_settings


class DeliveryDeduplicator:
    """Tracks seen `X-GitHub-Delivery` identifiers so duplicates are skipped."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        resolved = db_path if db_path is not None else get_settings().audit_database_path
        self._db_path = Path(resolved)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS seen_deliveries (
                    delivery_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    received_at TEXT NOT NULL
                )
                """
            )

    def is_seen(self, delivery_id: str) -> bool:
        """Return True if this delivery ID has already been recorded."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM seen_deliveries WHERE delivery_id = ?",
                (delivery_id,),
            ).fetchone()
        return row is not None

    def mark_seen(self, delivery_id: str, event_type: str) -> bool:
        """Atomically record a delivery ID.

        Returns True if this is a new delivery, or False if it was already seen.
        """
        received_at = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO seen_deliveries (delivery_id, event_type, received_at)
                VALUES (?, ?, ?)
                """,
                (delivery_id, event_type, received_at),
            )
            return cursor.rowcount == 1
