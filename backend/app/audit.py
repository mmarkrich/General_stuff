from fastapi import Request
from sqlalchemy.orm import Session

from .enums import ActivityAction
from .models import ActivityLog


def log_activity(
    db: Session,
    *,
    action: ActivityAction,
    actor_id: str | None = None,
    event_id: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    metadata: dict | None = None,
    request: Request | None = None,
    commit: bool = True,
) -> ActivityLog:
    """Append an immutable audit row. Never mutate or delete these."""
    ip = None
    session_id = None
    if request is not None:
        ip = request.client.host if request.client else None
        session_id = getattr(request.state, "session_id", None)

    entry = ActivityLog(
        action=action,
        actor_id=actor_id,
        event_id=event_id,
        target_type=target_type,
        target_id=target_id,
        activity_metadata=metadata or {},
        ip_address=ip,
        session_id=session_id,
    )
    db.add(entry)
    if commit:
        db.commit()
    return entry
