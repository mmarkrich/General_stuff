"""Sealed-bid integrity — the single most important regulatory control.

Enforcement is **server-authoritative** and made at request time against the
server clock. It does NOT trust the stored event status, the client, or any
flag a buyer could influence: even if the lifecycle scheduler has not yet run,
bid content is refused until `event_close_datetime` has truly passed.
"""

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from .audit import log_activity
from .enums import (
    ActivityAction,
    ApprovalStatus,
    BUYER_SIDE_ROLES,
    DocumentCategory,
    EventStatus,
)
from .models import Document, EventParticipant, RFPEvent, User
from .timeutil import as_utc, utcnow

SEALED_CATEGORIES = {DocumentCategory.BID_SUBMITTAL, DocumentCategory.BAFO_SUBMITTAL}


def bids_are_sealed(event: RFPEvent) -> bool:
    """True while bid content must stay hidden from every buyer-side role.

    Sealed until the close deadline has passed (server time). A canceled or
    draft event is treated as sealed.
    """
    close = as_utc(event.event_close_datetime)
    if event.status in (EventStatus.DRAFT, EventStatus.PENDING, EventStatus.CANCELED):
        return True
    if close is None:
        return True
    return utcnow() < close


def event_accepting_bids(event: RFPEvent) -> bool:
    """True when proposers may upload bid submittals (event is open)."""
    if event.status == EventStatus.CANCELED:
        return False
    open_dt = as_utc(event.event_open_datetime)
    close_dt = as_utc(event.event_close_datetime)
    if open_dt is None or close_dt is None:
        return False
    now = utcnow()
    in_window = open_dt <= now < close_dt
    if in_window:
        return True
    # After close, only if late submissions are explicitly allowed.
    return now >= close_dt and event.accept_late_submissions


def effective_status(event: RFPEvent) -> str:
    """Display status reconciled with the server clock (read-only helper)."""
    if event.status in (
        EventStatus.DRAFT,
        EventStatus.CANCELED,
        EventStatus.COMPLETED,
        EventStatus.POST_BID,
        EventStatus.BAFO,
    ):
        return event.status.value
    now = utcnow()
    open_dt = as_utc(event.event_open_datetime)
    close_dt = as_utc(event.event_close_datetime)
    if close_dt and now >= close_dt:
        return EventStatus.CLOSED.value
    if open_dt and now >= open_dt:
        return EventStatus.OPEN.value
    return EventStatus.PENDING.value


def is_approved_proposer(db: Session, user: User, event: RFPEvent) -> bool:
    part = (
        db.query(EventParticipant)
        .filter(
            EventParticipant.event_id == event.id,
            EventParticipant.user_id == user.id,
            EventParticipant.approval_status == ApprovalStatus.APPROVED,
        )
        .first()
    )
    return part is not None


def assert_can_read_bid_content(
    db: Session,
    user: User,
    event: RFPEvent,
    document: Document,
    request: Request | None = None,
) -> None:
    """Gatekeeper for reading/downloading a single document's *content*.

    Raises 403 (and writes an audit row) on any disallowed access. This is the
    one function every content-serving path must call.
    """
    if document.document_category in SEALED_CATEGORIES:
        # Proposer: may read only their own submittal, any time.
        if user.role_type not in BUYER_SIDE_ROLES:
            if document.owner_user_id != user.id:
                raise HTTPException(
                    status.HTTP_403_FORBIDDEN, "Proposers may only access their own submittals."
                )
            return
        # Buyer-side: blocked entirely while sealed. Record the attempt.
        if bids_are_sealed(event):
            log_activity(
                db,
                action=ActivityAction.ACCESS_DENIED_SEALED_BID,
                actor_id=user.id,
                event_id=event.id,
                target_type="Document",
                target_id=document.id,
                metadata={
                    "reason": "Buyer-side access to sealed bid before close deadline",
                    "role": user.role_type.value,
                    "event_close_datetime": (
                        as_utc(event.event_close_datetime).isoformat()
                        if event.event_close_datetime
                        else None
                    ),
                },
                request=request,
            )
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Sealed bid: submittal content is locked until the event close deadline.",
            )
        return

    # Non-bid documents (RFP package, pre-bid, post-bid).
    if user.role_type not in BUYER_SIDE_ROLES:
        # Proposers need approval and an open/available event to read RFP docs.
        if not is_approved_proposer(db, user, event):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, "Proposer is not an approved participant."
            )
        open_dt = as_utc(event.event_open_datetime)
        if document.document_category == DocumentCategory.RFP_PACKAGE:
            if open_dt is None or utcnow() < open_dt:
                raise HTTPException(
                    status.HTTP_403_FORBIDDEN, "RFP documents are not yet available."
                )
        if document.document_category == DocumentCategory.BUYER_COLLABORATION:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not visible to proposers.")
