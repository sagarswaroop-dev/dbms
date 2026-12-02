from fastapi import APIRouter
from app.db.database import db
from app.schemas.inventory import AcknowledgeResponse, NotificationsListResponse

router = APIRouter(prefix="/api/notifications", tags=["Reorder Notifications"])


@router.get("", response_model=NotificationsListResponse)
def get_notifications() -> dict:
    """Option 6 (View): Fetch PENDING and ACKNOWLEDGED reorder notifications."""
    pending = db.list_notifications(status="PENDING")
    acknowledged = db.list_notifications(status="ACKNOWLEDGED")
    return {
        "pending": pending,
        "acknowledged": acknowledged,
        "pending_count": len(pending),
    }


@router.post("/acknowledge", response_model=AcknowledgeResponse)
def acknowledge_all_pending() -> dict:
    """Option 6 (Acknowledge): Mark all PENDING alerts as ACKNOWLEDGED."""
    result = db.acknowledge_pending_notifications()
    count = result["acknowledged_count"]
    msg = (
        f"Marked {count} pending reorder alert(s) as ACKNOWLEDGED."
        if count > 0
        else "No pending reorder alerts to acknowledge."
    )
    return {"acknowledged_count": count, "message": msg}


@router.post("/{notification_id}/acknowledge", response_model=AcknowledgeResponse)
def acknowledge_single_notification(notification_id: int) -> dict:
    """Acknowledge a specific PENDING reorder notification."""
    result = db.acknowledge_pending_notifications(notification_id=notification_id)
    count = result["acknowledged_count"]
    msg = (
        f"Alert #{notification_id} marked as ACKNOWLEDGED."
        if count > 0
        else f"Alert #{notification_id} was already ACKNOWLEDGED."
    )
    return {"acknowledged_count": count, "message": msg}
