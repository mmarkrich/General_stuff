from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..database import get_db
from ..enums import (
    ActivityAction,
    BidFormat,
    EventStatus,
    ParticipantRole,
    RoleType,
)
from ..models import EventParticipant, RFPEvent, User
from ..rbac import require
from ..schemas import EventCreate, EventOut, EventUpdate
from ..sealed_bid import bids_are_sealed, effective_status
from ..security import get_current_user
from ..timeutil import utcnow

router = APIRouter(prefix="/api/events", tags=["events"])

BUYER_SIDE = {RoleType.ADMIN, RoleType.ECM, RoleType.BUYER_REP, RoleType.IO, RoleType.IE}


def event_to_out(event: RFPEvent) -> EventOut:
    out = EventOut.model_validate(event)
    out.effective_status = effective_status(event)
    out.bids_sealed = bids_are_sealed(event)
    return out


def _visible_events(db: Session, user: User) -> list[RFPEvent]:
    if user.role_type in (RoleType.ADMIN, RoleType.ECM):
        return db.query(RFPEvent).order_by(RFPEvent.created_at.desc()).all()
    # Everyone else sees only events they participate in.
    event_ids = [
        p.event_id
        for p in db.query(EventParticipant).filter(EventParticipant.user_id == user.id).all()
    ]
    if not event_ids:
        return []
    return (
        db.query(RFPEvent)
        .filter(RFPEvent.id.in_(event_ids))
        .order_by(RFPEvent.created_at.desc())
        .all()
    )


def get_event_or_404(db: Session, event_id: str) -> RFPEvent:
    event = db.get(RFPEvent, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found.")
    return event


def assert_event_visible(db: Session, user: User, event: RFPEvent) -> None:
    if user.role_type in (RoleType.ADMIN, RoleType.ECM):
        return
    part = (
        db.query(EventParticipant)
        .filter(EventParticipant.event_id == event.id, EventParticipant.user_id == user.id)
        .first()
    )
    if part is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not a participant on this event.")


@router.get("", response_model=list[EventOut])
def list_events(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [event_to_out(e) for e in _visible_events(db, user)]


@router.post("", response_model=EventOut, status_code=201)
def create_event(
    payload: EventCreate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require(user, "events.create")
    if db.query(RFPEvent).filter(RFPEvent.event_number == payload.event_number).first():
        raise HTTPException(409, "Event number already exists.")

    event = RFPEvent(
        **payload.model_dump(),
        bid_format=BidFormat.SEALED_BID,
        status=EventStatus.DRAFT,
        created_by=user.id,
    )
    db.add(event)
    db.flush()
    # Creator becomes ECM Lead participant.
    db.add(
        EventParticipant(
            event_id=event.id,
            user_id=user.id,
            participant_role=ParticipantRole.ECM_LEAD,
        )
    )
    db.commit()
    db.refresh(event)
    log_activity(
        db, action=ActivityAction.EVENT_CREATED, actor_id=user.id, event_id=event.id,
        target_type="Event", target_id=event.id,
        metadata={"event_number": event.event_number}, request=request,
    )
    return event_to_out(event)


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    # Track proposer/visitor last-visited for the Status tab.
    part = (
        db.query(EventParticipant)
        .filter(EventParticipant.event_id == event.id, EventParticipant.user_id == user.id)
        .first()
    )
    if part:
        part.last_visited_at = utcnow()
        db.commit()
    return event_to_out(event)


@router.put("/{event_id}", response_model=EventOut)
def update_event(
    event_id: str,
    payload: EventUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require(user, "events.edit")
    event = get_event_or_404(db, event_id)
    data = payload.model_dump(exclude_unset=True)
    new_status = data.pop("status", None)
    for k, v in data.items():
        setattr(event, k, v)
    if new_status is not None:
        _apply_status_change(db, event, EventStatus(new_status), user, request)
    db.commit()
    db.refresh(event)
    log_activity(
        db, action=ActivityAction.SETTINGS_CHANGED, actor_id=user.id, event_id=event.id,
        target_type="Event", target_id=event.id, metadata={"changed": list(data.keys())},
        request=request,
    )
    return event_to_out(event)


def _apply_status_change(db, event, new_status, user, request):
    event.status = new_status
    if new_status == EventStatus.OPEN:
        log_activity(
            db, action=ActivityAction.EVENT_OPENED, actor_id=user.id, event_id=event.id,
            target_type="Event", target_id=event.id, request=request, commit=False,
        )
    elif new_status == EventStatus.CLOSED:
        log_activity(
            db, action=ActivityAction.EVENT_CLOSED, actor_id=user.id, event_id=event.id,
            target_type="Event", target_id=event.id, request=request, commit=False,
        )


@router.post("/{event_id}/cancel", response_model=EventOut)
def cancel_event(
    event_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require(user, "events.edit")
    event = get_event_or_404(db, event_id)
    event.status = EventStatus.CANCELED
    db.commit()
    db.refresh(event)
    log_activity(
        db, action=ActivityAction.SETTINGS_CHANGED, actor_id=user.id, event_id=event.id,
        target_type="Event", target_id=event.id, metadata={"canceled": True}, request=request,
    )
    return event_to_out(event)
