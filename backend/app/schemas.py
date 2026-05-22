from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from . import enums


# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    mfa_code: str | None = None


class RegisterRequest(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None = None
    company_name: str
    duns_number: str | None = None
    website_url: str | None = None
    password: str
    confirm_password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    mfa_required: bool = False
    user: "UserOut"


# ---------- User / Company ----------
class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    company_type: enums.CompanyType
    duns_number: str | None = None
    website_url: str | None = None
    diversity_classifications: list = []
    products_services: list = []


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: str
    first_name: str
    last_name: str
    title: str | None = None
    role_type: enums.RoleType
    status: enums.UserStatus
    company_id: str | None = None
    mfa_enabled: bool = False


class UserCreate(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    title: str | None = None
    role_type: enums.RoleType
    password: str
    company_id: str | None = None


# ---------- Events ----------
class EventCreate(BaseModel):
    title: str
    event_number: str
    docket_number: str | None = None
    island: enums.Island
    description: str | None = None
    pre_bid_enabled: bool = False
    pre_bid_open_datetime: datetime | None = None
    pre_bid_close_datetime: datetime | None = None
    event_open_datetime: datetime | None = None
    event_close_datetime: datetime | None = None
    post_bid_enabled: bool = False
    accept_late_submissions: bool = False


class EventUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: enums.EventStatus | None = None
    event_open_datetime: datetime | None = None
    event_close_datetime: datetime | None = None
    accept_late_submissions: bool | None = None


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    event_number: str
    title: str
    description: str | None = None
    bid_format: enums.BidFormat
    status: enums.EventStatus
    effective_status: str | None = None
    bids_sealed: bool | None = None
    pre_bid_enabled: bool
    event_open_datetime: datetime | None = None
    event_close_datetime: datetime | None = None
    accept_late_submissions: bool
    docket_number: str | None = None
    island: enums.Island
    round_number: int
    parent_event_id: str | None = None
    created_at: datetime


# ---------- Participants ----------
class ParticipantInvite(BaseModel):
    user_id: str
    participant_role: enums.ParticipantRole
    team_name: str | None = None


class ParticipantUpdate(BaseModel):
    approval_status: enums.ApprovalStatus | None = None
    bid_intention: enums.BidIntention | None = None
    participant_role: enums.ParticipantRole | None = None


class ParticipantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    participant_role: enums.ParticipantRole
    approval_status: enums.ApprovalStatus
    bid_intention: enums.BidIntention | None = None
    team_name: str | None = None
    user: UserOut | None = None


# ---------- Documents ----------
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    document_category: enums.DocumentCategory
    document_type: str
    file_name: str
    file_size_bytes: int
    reference_id: str | None = None
    description: str | None = None
    upload_timestamp: datetime
    is_late: bool
    phase: enums.Phase
    team_name: str | None = None
    checksum_sha256: str | None = None


class SealedTeamSummary(BaseModel):
    """What buyer-side roles see for sealed bids: metadata only, no content."""
    team_name: str
    file_count: int
    last_upload_timestamp: datetime | None = None


# ---------- Audit ----------
class ActivityLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    action: enums.ActivityAction
    actor_id: str | None = None
    actor_name: str | None = None
    target_type: str | None = None
    target_id: str | None = None
    activity_metadata: dict = {}
    ip_address: str | None = None
    timestamp: datetime


TokenResponse.model_rebuild()
