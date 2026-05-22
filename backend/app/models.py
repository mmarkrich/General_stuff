import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from . import enums
from .database import Base
from .timeutil import utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


def _enum(e):
    # Store enum *values* (not names) and validate against them.
    return SAEnum(e, values_callable=lambda x: [m.value for m in x])


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
    duns_number: Mapped[str | None] = mapped_column(String)
    website_url: Mapped[str | None] = mapped_column(String)
    company_type: Mapped[enums.CompanyType] = mapped_column(_enum(enums.CompanyType))
    addresses: Mapped[list] = mapped_column(JSON, default=list)
    diversity_classifications: Mapped[list] = mapped_column(JSON, default=list)
    products_services: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    users: Mapped[list["User"]] = relationship(back_populates="company")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    first_name: Mapped[str] = mapped_column(String, nullable=False)
    last_name: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str | None] = mapped_column(String)
    phone: Mapped[str | None] = mapped_column(String)
    cell_phone: Mapped[str | None] = mapped_column(String)
    company_id: Mapped[str | None] = mapped_column(ForeignKey("companies.id"))
    role_type: Mapped[enums.RoleType] = mapped_column(_enum(enums.RoleType))
    timezone: Mapped[str] = mapped_column(String, default="Pacific/Honolulu")
    status: Mapped[enums.UserStatus] = mapped_column(
        _enum(enums.UserStatus), default=enums.UserStatus.PENDING
    )
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mfa_secret: Mapped[str | None] = mapped_column(String)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)

    company: Mapped[Company | None] = relationship(back_populates="users")


class RFPEvent(Base):
    __tablename__ = "rfp_events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    event_number: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    bid_format: Mapped[enums.BidFormat] = mapped_column(
        _enum(enums.BidFormat), default=enums.BidFormat.SEALED_BID
    )
    status: Mapped[enums.EventStatus] = mapped_column(
        _enum(enums.EventStatus), default=enums.EventStatus.DRAFT
    )
    pre_bid_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    pre_bid_open_datetime: Mapped[datetime | None] = mapped_column(DateTime)
    pre_bid_close_datetime: Mapped[datetime | None] = mapped_column(DateTime)
    event_open_datetime: Mapped[datetime | None] = mapped_column(DateTime)
    event_close_datetime: Mapped[datetime | None] = mapped_column(DateTime)
    post_bid_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    post_bid_close_datetime: Mapped[datetime | None] = mapped_column(DateTime)
    bafo_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    accept_late_submissions: Mapped[bool] = mapped_column(Boolean, default=False)
    docket_number: Mapped[str | None] = mapped_column(String)
    island: Mapped[enums.Island] = mapped_column(_enum(enums.Island))
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    # BAFO linkage (Phase 2 surface, modeled now)
    parent_event_id: Mapped[str | None] = mapped_column(ForeignKey("rfp_events.id"))
    round_number: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class EventParticipant(Base):
    __tablename__ = "event_participants"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    event_id: Mapped[str] = mapped_column(ForeignKey("rfp_events.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    participant_role: Mapped[enums.ParticipantRole] = mapped_column(
        _enum(enums.ParticipantRole)
    )
    approval_status: Mapped[enums.ApprovalStatus] = mapped_column(
        _enum(enums.ApprovalStatus), default=enums.ApprovalStatus.PENDING_APPROVAL
    )
    bid_intention: Mapped[enums.BidIntention | None] = mapped_column(
        _enum(enums.BidIntention)
    )
    team_name: Mapped[str | None] = mapped_column(String)
    invited_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime)
    last_visited_at: Mapped[datetime | None] = mapped_column(DateTime)
    nda_executed: Mapped[bool] = mapped_column(Boolean, default=False)
    nda_executed_date: Mapped[datetime | None] = mapped_column(DateTime)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    event_id: Mapped[str] = mapped_column(ForeignKey("rfp_events.id"), index=True)
    uploaded_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    document_category: Mapped[enums.DocumentCategory] = mapped_column(
        _enum(enums.DocumentCategory)
    )
    document_type: Mapped[str] = mapped_column(String)
    file_name: Mapped[str] = mapped_column(String, nullable=False)
    file_path: Mapped[str] = mapped_column(String, nullable=False)  # encrypted blob key
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    mime_type: Mapped[str | None] = mapped_column(String)
    reference_id: Mapped[str | None] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(Text)
    upload_timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    is_late: Mapped[bool] = mapped_column(Boolean, default=False)
    phase: Mapped[enums.Phase] = mapped_column(_enum(enums.Phase), default=enums.Phase.BID)
    # SEALED BID: false for BID_SUBMITTAL until the event closes.
    visible_to_buyer: Mapped[bool] = mapped_column(Boolean, default=True)
    checksum_sha256: Mapped[str | None] = mapped_column(String)
    # Owning proposer team participant (so proposers see only their own)
    owner_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    team_name: Mapped[str | None] = mapped_column(String)


class ActivityLog(Base):
    """Immutable audit trail. Rows are append-only — never updated or deleted."""

    __tablename__ = "activity_log"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    event_id: Mapped[str | None] = mapped_column(ForeignKey("rfp_events.id"), index=True)
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[enums.ActivityAction] = mapped_column(_enum(enums.ActivityAction))
    target_type: Mapped[str | None] = mapped_column(String)
    target_id: Mapped[str | None] = mapped_column(String)
    activity_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    ip_address: Mapped[str | None] = mapped_column(String)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    session_id: Mapped[str | None] = mapped_column(String)


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    event_id: Mapped[str] = mapped_column(ForeignKey("rfp_events.id"), index=True)
    thread_id: Mapped[str] = mapped_column(String, default=_uuid, index=True)
    sender_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    recipient_type: Mapped[enums.MessageRecipientType] = mapped_column(
        _enum(enums.MessageRecipientType)
    )
    recipient_ids: Mapped[list] = mapped_column(JSON, default=list)
    subject: Mapped[str] = mapped_column(String)
    body: Mapped[str] = mapped_column(Text)
    attachment_ids: Mapped[list] = mapped_column(JSON, default=list)
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    read_by: Mapped[list] = mapped_column(JSON, default=list)  # [{user_id, read_at}]


class ScheduledActivity(Base):
    __tablename__ = "scheduled_activities"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    event_id: Mapped[str] = mapped_column(ForeignKey("rfp_events.id"), index=True)
    description: Mapped[str] = mapped_column(String)
    scheduled_datetime: Mapped[datetime | None] = mapped_column(DateTime)
    assignee_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    visible_to_proposers: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[enums.ScheduledActivityStatus] = mapped_column(
        _enum(enums.ScheduledActivityStatus),
        default=enums.ScheduledActivityStatus.SCHEDULED,
    )
