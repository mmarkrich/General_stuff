from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..database import get_db
from ..enums import ActivityAction, ApprovalStatus, ParticipantRole, RoleType
from ..models import EventParticipant, User
from ..rbac import require
from ..schemas import ParticipantInvite, ParticipantOut, ParticipantUpdate, UserOut
from ..security import get_current_user
from ..timeutil import utcnow
from .events import BUYER_SIDE, assert_event_visible, get_event_or_404

router = APIRouter(prefix="/api/events/{event_id}/participants", tags=["participants"])

PROPOSER_ROLES = {ParticipantRole.PROPOSER_PRIMARY, ParticipantRole.PROPOSER_MEMBER}


def _to_out(db: Session, p: EventParticipant) -> ParticipantOut:
    out = ParticipantOut.model_validate(p)
    u = db.get(User, p.user_id)
    out.user = UserOut.model_validate(u) if u else None
    return out


@router.get("", response_model=list[ParticipantOut])
def list_participants(
    event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    parts = db.query(EventParticipant).filter(EventParticipant.event_id == event_id).all()

    # Proposers must never see other proposers — only buyer-side + themselves.
    if user.role_type == RoleType.PROPOSER:
        parts = [
            p
            for p in parts
            if p.participant_role not in PROPOSER_ROLES or p.user_id == user.id
        ]
    return [_to_out(db, p) for p in parts]


@router.post("", response_model=ParticipantOut, status_code=201)
def invite_participant(
    event_id: str,
    payload: ParticipantInvite,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require(user, "events.edit")
    event = get_event_or_404(db, event_id)
    target = db.get(User, payload.user_id)
    if target is None:
        raise HTTPException(404, "User not found.")
    existing = (
        db.query(EventParticipant)
        .filter(
            EventParticipant.event_id == event_id,
            EventParticipant.user_id == payload.user_id,
        )
        .first()
    )
    if existing:
        raise HTTPException(409, "User is already a participant.")

    is_proposer = payload.participant_role in PROPOSER_ROLES
    part = EventParticipant(
        event_id=event_id,
        user_id=payload.user_id,
        participant_role=payload.participant_role,
        team_name=payload.team_name,
        approval_status=(
            ApprovalStatus.PENDING_APPROVAL if is_proposer else ApprovalStatus.APPROVED
        ),
    )
    db.add(part)
    db.commit()
    db.refresh(part)
    log_activity(
        db,
        action=ActivityAction.SUPPLIER_INVITED if is_proposer else ActivityAction.ACCESS_GRANTED,
        actor_id=user.id, event_id=event_id, target_type="User", target_id=payload.user_id,
        metadata={"role": payload.participant_role.value, "team": payload.team_name},
        request=request,
    )
    return _to_out(db, part)


@router.put("/{pid}", response_model=ParticipantOut)
def update_participant(
    event_id: str,
    pid: str,
    payload: ParticipantUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require(user, "proposers.approve")
    part = db.get(EventParticipant, pid)
    if part is None or part.event_id != event_id:
        raise HTTPException(404, "Participant not found.")

    data = payload.model_dump(exclude_unset=True)
    if "approval_status" in data:
        new_status = ApprovalStatus(data["approval_status"])
        part.approval_status = new_status
        if new_status == ApprovalStatus.APPROVED:
            part.approved_at = utcnow()
            log_activity(
                db, action=ActivityAction.SUPPLIER_APPROVED, actor_id=user.id,
                event_id=event_id, target_type="User", target_id=part.user_id, request=request,
            )
    if "bid_intention" in data:
        part.bid_intention = data["bid_intention"]
    if "participant_role" in data:
        part.participant_role = data["participant_role"]
    db.commit()
    db.refresh(part)
    return _to_out(db, part)
