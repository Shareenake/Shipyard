"""GitHub webhook ingestion endpoint."""

import json
import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status

from shipyard.events.handler import handle_event
from shipyard.events.recorder import sanitize_delivery_id
from shipyard.events.repository import EventRepository
from shipyard.github.webhooks import verify_signature
from shipyard.settings import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["GitHub"])


@router.post("/github", status_code=status.HTTP_202_ACCEPTED)
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    """Verify, deduplicate, record, and asynchronously handle GitHub webhooks."""
    settings = get_settings()

    # 1. Read the raw request body and verify HMAC signature before parsing JSON.
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    if not verify_signature(settings.github_webhook_secret, body, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )

    # 2. Validate required GitHub metadata headers.
    raw_delivery_id = request.headers.get("X-GitHub-Delivery")
    if not raw_delivery_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing X-GitHub-Delivery header",
        )
    try:
        delivery_id = sanitize_delivery_id(raw_delivery_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    event_type = request.headers.get("X-GitHub-Event") or "unknown"

    # 3. Skip deliveries already seen.
    repository = EventRepository(
        storage_dir=settings.event_storage_path,
        db_path=settings.audit_database_path,
    )
    if repository.is_duplicate(delivery_id):
        logger.info("Skipping duplicate delivery_id=%s", delivery_id)
        return {
            "status": "duplicate",
            "event": event_type,
            "delivery_id": delivery_id,
        }

    # 4. Parse the verified raw bytes as JSON.
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload",
        ) from exc
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook payload must be a JSON object",
        )

    # 5. Persist raw event envelope to events/recorded/<delivery_id>.json.
    saved_path = repository.save_if_new(delivery_id, event_type, payload)
    if saved_path is None:
        return {
            "status": "duplicate",
            "event": event_type,
            "delivery_id": delivery_id,
        }

    # 6. Return 202 immediately and process the event in the background.
    background_tasks.add_task(
        handle_event,
        delivery_id,
        event_type,
        payload,
        dry_run=settings.dry_run,
    )

    logger.info(
        "Accepted GitHub webhook event=%s delivery_id=%s saved=%s",
        event_type,
        delivery_id,
        saved_path,
    )
    return {
        "status": "accepted",
        "event": event_type,
        "delivery_id": delivery_id,
    }
