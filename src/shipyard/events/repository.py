"""Event storage repository combining recording and deduplication."""

from pathlib import Path
from typing import Any

from shipyard.events.deduplicator import DeliveryDeduplicator
from shipyard.events.recorder import record_event, sanitize_delivery_id


class EventRepository:
    """Persists raw webhook payloads and deduplicates deliveries."""

    def __init__(
        self,
        *,
        storage_dir: str | Path | None = None,
        db_path: str | Path | None = None,
    ) -> None:
        self._storage_dir = storage_dir
        self._deduplicator = DeliveryDeduplicator(db_path=db_path)

    def is_duplicate(self, delivery_id: str) -> bool:
        """Return True if this delivery ID has already been processed/saved."""
        return self._deduplicator.is_seen(delivery_id)

    def save_if_new(
        self,
        delivery_id: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> Path | None:
        """Deduplicate and save a raw event payload without overwriting duplicates.

        Returns the saved file path for new deliveries, or None for duplicates.
        """
        safe_id = sanitize_delivery_id(delivery_id)
        if self._deduplicator.is_seen(safe_id):
            return None

        path = record_event(
            safe_id,
            event_type,
            payload,
            storage_dir=self._storage_dir,
        )
        if not self._deduplicator.mark_seen(safe_id, event_type):
            return None
        return path
