"""Idempotent demo seed. Creates HECO + observer + proposer orgs, one user per
role, and two events: one OPEN (bids sealed) and one CLOSED (bids visible, late
flag demonstrated)."""

from datetime import timedelta

from sqlalchemy.orm import Session

from . import storage
from .enums import (
    ApprovalStatus,
    BidFormat,
    BidIntention,
    CompanyType,
    DocumentCategory,
    EventStatus,
    Island,
    ParticipantRole,
    Phase,
    RoleType,
    UserStatus,
)
from .models import (
    Company,
    Document,
    EventParticipant,
    RFPEvent,
    User,
)
from .security import hash_password
from .timeutil import utcnow

DEMO_PASSWORD = "Password1!"


def _company(db, name, ctype, **kw):
    c = Company(name=name, company_type=ctype, **kw)
    db.add(c)
    db.flush()
    return c


def _user(db, email, first, last, role, company, *, status=UserStatus.ACTIVE, title=None):
    u = User(
        email=email,
        password_hash=hash_password(DEMO_PASSWORD),
        first_name=first,
        last_name=last,
        title=title,
        role_type=role,
        company_id=company.id if company else None,
        status=status,
        mfa_enabled=False,  # disabled for demo; TOTP flow is implemented in auth
    )
    db.add(u)
    db.flush()
    return u


def _participant(db, event, user, role, *, approval=ApprovalStatus.APPROVED, team=None, intention=None):
    p = EventParticipant(
        event_id=event.id,
        user_id=user.id,
        participant_role=role,
        approval_status=approval,
        team_name=team,
        bid_intention=intention,
        approved_at=utcnow() if approval == ApprovalStatus.APPROVED else None,
    )
    db.add(p)
    db.flush()
    return p


def _doc(db, event, uploader, category, doc_type, fname, body, *, phase=Phase.BID,
         owner=None, team=None, visible=True, late=False, when=None):
    d = Document(
        event_id=event.id,
        uploaded_by=uploader.id,
        document_category=category,
        document_type=doc_type,
        file_name=fname,
        file_path="",
        mime_type="application/octet-stream",
        phase=phase,
        visible_to_buyer=visible,
        owner_user_id=owner.id if owner else None,
        team_name=team,
        is_late=late,
        upload_timestamp=when or utcnow(),
    )
    db.add(d)
    db.flush()
    key, checksum, size = storage.save(d.id, body)
    d.file_path = key
    d.checksum_sha256 = checksum
    d.file_size_bytes = size
    db.flush()
    return d


def seed_if_empty(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    now = utcnow()

    # --- Organizations ---
    heco = _company(db, "Hawaiian Electric Company", CompanyType.BUYER,
                    website_url="https://www.hawaiianelectric.com")
    puc = _company(db, "PUC Independent Observer", CompanyType.OBSERVER)
    ie_co = _company(db, "Stantec Interconnection Engineering", CompanyType.ENGINEER)
    sun = _company(db, "Sun Pacific Renewables", CompanyType.PROPOSER,
                   diversity_classifications=["SBE"], products_services=["Utility Solar PV", "BESS"])
    island = _company(db, "Island Grid Storage LLC", CompanyType.PROPOSER,
                      products_services=["Standalone BESS"])
    puna = _company(db, "Puna Solar Partners", CompanyType.PROPOSER,
                    diversity_classifications=["MBE"], products_services=["Solar+Storage"])

    # --- Users (one per role + three proposers) ---
    admin = _user(db, "admin@hawaiianelectric.com", "Alana", "Admin", RoleType.ADMIN, heco,
                  title="Platform Administrator")
    ecm = _user(db, "ecm@hawaiianelectric.com", "Malia", "Keawe", RoleType.ECM, heco,
                title="Event/Category Manager, Renewable Acquisition")
    buyer = _user(db, "buyer@hawaiianelectric.com", "Daniel", "Souza", RoleType.BUYER_REP, heco,
                  title="Buyer Representative")
    io = _user(db, "observer@puc.hawaii.gov", "Iris", "Observer", RoleType.IO, puc,
               title="Independent Observer")
    ie = _user(db, "engineer@stantec.com", "Eric", "Nakamura", RoleType.IE, ie_co,
               title="Independent Engineer")
    p_sun = _user(db, "lana@sunpacific.com", "Lana", "Costa", RoleType.PROPOSER, sun)
    p_island = _user(db, "kai@islandstorage.com", "Kai", "Mendoza", RoleType.PROPOSER, island)
    p_puna = _user(db, "maile@punasolar.com", "Maile", "Akana", RoleType.PROPOSER, puna)
    # A pending proposer to demo the approval workflow.
    _user(db, "pending@newbidder.com", "Noa", "Pending", RoleType.PROPOSER, puna,
          status=UserStatus.PENDING)

    def buyer_team(event):
        _participant(db, event, ecm, ParticipantRole.ECM_LEAD)
        _participant(db, event, buyer, ParticipantRole.BUYER_REP)
        _participant(db, event, io, ParticipantRole.INDEPENDENT_OBSERVER)
        _participant(db, event, ie, ParticipantRole.INDEPENDENT_ENGINEER)

    # ===================================================================
    # EVENT 1 — OPEN. Bids are SEALED (buyer-side sees lock + summary only).
    # ===================================================================
    e1 = RFPEvent(
        event_number="IGP-2026-OAHU-001",
        title="Stage 3 Oahu Renewable Dispatchable Generation and Energy Storage RFP",
        description="Competitive solicitation for utility-scale renewable dispatchable "
                    "generation and energy storage on Oahu under the Hawaii PUC Competitive "
                    "Bidding Framework.",
        bid_format=BidFormat.SEALED_BID,
        status=EventStatus.OPEN,
        docket_number="2024-0258",
        island=Island.OAHU,
        created_by=ecm.id,
        event_open_datetime=now - timedelta(days=2),
        event_close_datetime=now + timedelta(days=5),
        accept_late_submissions=False,
    )
    db.add(e1)
    db.flush()
    buyer_team(e1)
    _participant(db, e1, p_sun, ParticipantRole.PROPOSER_PRIMARY,
                 team="Sun Pacific Renewables", intention=BidIntention.BIDDING)
    _participant(db, e1, p_island, ParticipantRole.PROPOSER_PRIMARY,
                 team="Island Grid Storage", intention=BidIntention.BIDDING)
    _participant(db, e1, p_puna, ParticipantRole.PROPOSER_PRIMARY,
                 team="Puna Solar Partners", intention=BidIntention.TENTATIVE)

    # ECM RFP package (visible to approved proposers).
    _doc(db, e1, ecm, DocumentCategory.RFP_PACKAGE, "RFP Body",
         "IGP-2026-OAHU-001_RFP_Body.pdf",
         b"%PDF-1.4 HECO Stage 3 Oahu RFP body (demo)\n", phase=Phase.BID)
    _doc(db, e1, ecm, DocumentCategory.RFP_PACKAGE, "Model PPA",
         "Oahu_Model_Firm_PPA.docx", b"Model Power Purchase Agreement (demo)\n", phase=Phase.BID)

    # Sealed bid submittals — visible_to_buyer=False, locked until close.
    _doc(db, e1, p_sun, DocumentCategory.BID_SUBMITTAL, "Proposal",
         "SunPacific_P1_Proposal.pdf", b"Sun Pacific 120MW PV + 480MWh BESS proposal (SEALED)\n",
         owner=p_sun, team="Sun Pacific Renewables", visible=False)
    _doc(db, e1, p_sun, DocumentCategory.BID_SUBMITTAL, "Pricing Schedule",
         "SunPacific_P1_Pricing.xlsx", b"SEALED pricing workbook\n",
         owner=p_sun, team="Sun Pacific Renewables", visible=False)
    _doc(db, e1, p_island, DocumentCategory.BID_SUBMITTAL, "Proposal",
         "IslandGrid_StandaloneBESS.pdf", b"Island Grid 200MW/800MWh standalone BESS (SEALED)\n",
         owner=p_island, team="Island Grid Storage", visible=False)

    # ===================================================================
    # EVENT 2 — CLOSED. Bids are visible to buyer-side; one late submittal.
    # ===================================================================
    e2_open = now - timedelta(days=20)
    e2_close = now - timedelta(days=3)
    e2 = RFPEvent(
        event_number="IGP-2025-MAUI-007",
        title="Maui Firm Renewable Capacity RFP",
        description="Firm renewable capacity and storage solicitation for Maui.",
        bid_format=BidFormat.SEALED_BID,
        status=EventStatus.CLOSED,
        docket_number="2023-0412",
        island=Island.MAUI,
        created_by=ecm.id,
        event_open_datetime=e2_open,
        event_close_datetime=e2_close,
        accept_late_submissions=True,
    )
    db.add(e2)
    db.flush()
    buyer_team(e2)
    _participant(db, e2, p_sun, ParticipantRole.PROPOSER_PRIMARY,
                 team="Sun Pacific Renewables", intention=BidIntention.BIDDING)
    _participant(db, e2, p_puna, ParticipantRole.PROPOSER_PRIMARY,
                 team="Puna Solar Partners", intention=BidIntention.BIDDING)

    _doc(db, e2, ecm, DocumentCategory.RFP_PACKAGE, "RFP Body",
         "IGP-2025-MAUI-007_RFP_Body.pdf", b"%PDF-1.4 Maui RFP body (demo)\n")
    # On-time sealed bids (now visible since the event has closed).
    _doc(db, e2, p_sun, DocumentCategory.BID_SUBMITTAL, "Proposal",
         "SunPacific_Maui_Proposal.pdf", b"Sun Pacific Maui proposal\n",
         owner=p_sun, team="Sun Pacific Renewables", visible=True,
         when=e2_close - timedelta(hours=6))
    _doc(db, e2, p_puna, DocumentCategory.BID_SUBMITTAL, "Proposal",
         "PunaSolar_Maui_Proposal.pdf", b"Puna Solar Maui proposal\n",
         owner=p_puna, team="Puna Solar Partners", visible=True,
         when=e2_close - timedelta(hours=1))
    # A LATE submittal (after close) — flagged red in the UI.
    _doc(db, e2, p_puna, DocumentCategory.BID_SUBMITTAL, "Addendum",
         "PunaSolar_Maui_LateAddendum.pdf", b"Late addendum\n",
         owner=p_puna, team="Puna Solar Partners", visible=True, late=True,
         when=e2_close + timedelta(hours=2))

    db.commit()
