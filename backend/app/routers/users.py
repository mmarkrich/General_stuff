from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..database import get_db
from ..enums import ActivityAction, CompanyType, RoleType, UserStatus
from ..models import Company, User
from ..rbac import require
from ..schemas import UserCreate, UserOut
from ..security import get_current_user, hash_password, validate_password_strength

router = APIRouter(prefix="/api/users", tags=["users"])

BUYER_SIDE = {RoleType.ADMIN, RoleType.ECM, RoleType.BUYER_REP, RoleType.IO, RoleType.IE}


@router.get("", response_model=list[UserOut])
def search_users(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    q: str | None = Query(None),
    role: str | None = Query(None),
    side: str | None = Query(None, description="'buyer' or 'proposer'"),
):
    # ECM/ADMIN search the directory to staff events & invite proposers.
    if user.role_type not in (RoleType.ADMIN, RoleType.ECM):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not permitted.")
    query = db.query(User)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(User.email.ilike(like), User.first_name.ilike(like), User.last_name.ilike(like))
        )
    if role:
        query = query.filter(User.role_type == RoleType(role))
    if side == "buyer":
        query = query.filter(User.role_type.in_([r.value for r in BUYER_SIDE]))
    elif side == "proposer":
        query = query.filter(User.role_type == RoleType.PROPOSER)
    return query.order_by(User.last_name).limit(100).all()


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require(user, "users.manage")  # ADMIN only
    validate_password_strength(payload.password)
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(409, "Email already exists.")
    company_id = payload.company_id
    if company_id is None:
        heco = db.query(Company).filter(Company.company_type == CompanyType.BUYER).first()
        company_id = heco.id if heco else None
    new_user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        first_name=payload.first_name,
        last_name=payload.last_name,
        title=payload.title,
        role_type=payload.role_type,
        company_id=company_id,
        status=UserStatus.ACTIVE,
        mfa_enabled=payload.role_type in BUYER_SIDE,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    log_activity(
        db, action=ActivityAction.USER_CREATED, actor_id=user.id,
        target_type="User", target_id=new_user.id,
        metadata={"role": payload.role_type.value}, request=request,
    )
    return new_user


@router.get("/{user_id}/profile", response_model=UserOut)
def get_profile(
    user_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(404, "User not found.")
    if user.role_type not in (RoleType.ADMIN, RoleType.ECM) and user.id != user_id:
        raise HTTPException(403, "Not permitted.")
    return target
