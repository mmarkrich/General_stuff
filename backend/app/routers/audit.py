import csv
import io

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..enums import ActivityAction
from ..models import ActivityLog, User
from ..pdf_report import build_sealed_bid_report
from ..rbac import require
from ..schemas import ActivityLogOut
from ..security import get_current_user
from ..timeutil import to_hst
from .events import assert_event_visible, get_event_or_404

router = APIRouter(prefix="/api/events/{event_id}/audit-log", tags=["audit"])


def _enrich(db: Session, log: ActivityLog) -> ActivityLogOut:
    out = ActivityLogOut.model_validate(log)
    if log.actor_id:
        u = db.get(User, log.actor_id)
        out.actor_name = f"{u.first_name} {u.last_name}" if u else None
    return out


@router.get("", response_model=list[ActivityLogOut])
def get_audit_log(
    event_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    action: str | None = Query(None),
    actor_id: str | None = Query(None),
):
    require(user, "audit.view")
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    q = db.query(ActivityLog).filter(ActivityLog.event_id == event_id)
    if action:
        q = q.filter(ActivityLog.action == ActivityAction(action))
    if actor_id:
        q = q.filter(ActivityLog.actor_id == actor_id)
    logs = q.order_by(ActivityLog.timestamp.desc()).all()
    return [_enrich(db, log) for log in logs]


@router.get("/export")
def export_audit_csv(
    event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    require(user, "audit.export")
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    logs = (
        db.query(ActivityLog)
        .filter(ActivityLog.event_id == event_id)
        .order_by(ActivityLog.timestamp.asc())
        .all()
    )
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Timestamp (HST)", "Actor", "Action", "Target Type", "Target ID", "IP", "Metadata"])
    for log in logs:
        actor = db.get(User, log.actor_id) if log.actor_id else None
        actor_name = f"{actor.first_name} {actor.last_name}" if actor else ""
        hst = to_hst(log.timestamp)
        w.writerow([
            hst.strftime("%Y-%m-%d %I:%M:%S %p") if hst else "",
            actor_name, log.action.value, log.target_type or "",
            log.target_id or "", log.ip_address or "", str(log.activity_metadata or {}),
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{event.event_number}_audit.csv"'},
    )


@router.get("/sealed-bid-report")
def sealed_bid_report(
    event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    require(user, "audit.export")
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    pdf_bytes = build_sealed_bid_report(db, event, user)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{event.event_number}_Sealed_Bid_Integrity_Report.pdf"'
        },
    )
