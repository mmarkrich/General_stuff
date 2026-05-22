import uuid

import pyotp
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..config import settings
from ..database import get_db
from ..enums import ActivityAction, CompanyType, RoleType, UserStatus
from ..models import Company, User
from ..schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from ..security import (
    create_access_token,
    get_current_user,
    hash_password,
    validate_password_strength,
    verify_password,
)
from ..timeutil import as_utc, utcnow

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    generic = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
    if user is None:
        raise generic

    locked_until = as_utc(user.locked_until)
    if locked_until and utcnow() < locked_until:
        raise HTTPException(
            status.HTTP_423_LOCKED,
            "Account locked due to failed attempts. Try again later.",
        )

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= settings.max_failed_logins:
            from datetime import timedelta

            user.locked_until = utcnow() + timedelta(minutes=settings.lockout_minutes)
            user.failed_login_count = 0
        db.commit()
        raise generic

    if user.status == UserStatus.PENDING:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Account pending approval by a HECO administrator.",
        )
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Account is {user.status.value}.")

    # MFA gate (TOTP) for users with it enabled — HECO internal users.
    if user.mfa_enabled:
        if not payload.mfa_code:
            return TokenResponse(
                access_token="", mfa_required=True, user=UserOut.model_validate(user)
            )
        if not user.mfa_secret or not pyotp.TOTP(user.mfa_secret).verify(
            payload.mfa_code, valid_window=1
        ):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid MFA code.")

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = utcnow()
    session_id = str(uuid.uuid4())
    db.commit()

    log_activity(
        db, action=ActivityAction.LOGIN, actor_id=user.id, request=request,
        target_type="User", target_id=user.id,
    )
    token = create_access_token(user.id, session_id)
    # session id must be present for the audit row above; set on state too.
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if payload.password != payload.confirm_password:
        raise HTTPException(400, "Passwords do not match.")
    validate_password_strength(payload.password)
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(409, "An account with that email already exists.")

    company = (
        db.query(Company)
        .filter(Company.name == payload.company_name, Company.company_type == CompanyType.PROPOSER)
        .first()
    )
    if company is None:
        company = Company(
            name=payload.company_name,
            company_type=CompanyType.PROPOSER,
            duns_number=payload.duns_number,
            website_url=payload.website_url,
        )
        db.add(company)
        db.flush()

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        first_name=payload.first_name,
        last_name=payload.last_name,
        phone=payload.phone,
        company_id=company.id,
        role_type=RoleType.PROPOSER,
        status=UserStatus.PENDING,  # HECO ADMIN/ECM must approve
        mfa_enabled=False,
    )
    db.add(user)
    db.commit()

    log_activity(
        db, action=ActivityAction.USER_CREATED, actor_id=user.id,
        target_type="User", target_id=user.id,
        metadata={"self_registered": True, "role": "PROPOSER"}, request=request,
    )
    return {
        "message": "Registration received. Your account is pending HECO approval.",
        "user_id": user.id,
    }


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout")
def logout(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_activity(db, action=ActivityAction.LOGOUT, actor_id=user.id, request=request)
    return {"message": "Logged out."}
