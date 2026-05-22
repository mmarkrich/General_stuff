import io
import re
import zipfile

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from .. import storage
from ..audit import log_activity
from ..database import get_db
from ..enums import (
    ActivityAction,
    BUYER_SIDE_ROLES,
    DocumentCategory,
    Phase,
    RoleType,
)
from ..models import Document, EventParticipant, User
from ..rbac import require
from ..schemas import DocumentOut, SealedTeamSummary
from ..sealed_bid import (
    SEALED_CATEGORIES,
    assert_can_read_bid_content,
    bids_are_sealed,
    event_accepting_bids,
    is_approved_proposer,
)
from ..security import get_current_user
from ..timeutil import as_utc, utcnow
from .events import assert_event_visible, get_event_or_404

router = APIRouter(prefix="/api/events/{event_id}/documents", tags=["documents"])

FORBIDDEN_CHARS = re.compile(r"[*&#]")
PROPOSER_VISIBLE_CATEGORIES = {
    DocumentCategory.RFP_PACKAGE,
    DocumentCategory.PRE_BID,
    DocumentCategory.POST_BID,
}


def _sanitize_filename(name: str) -> str:
    name = name.replace("\\", "/").split("/")[-1].strip()
    if not name:
        raise HTTPException(400, "Invalid file name.")
    if FORBIDDEN_CHARS.search(name):
        raise HTTPException(400, "File name may not contain * & or # characters.")
    return name


def _unique_filename(db: Session, event_id: str, owner_user_id: str | None, name: str) -> str:
    base = name
    stem, dot, ext = base.partition(".")
    i = 1
    q = db.query(Document).filter(Document.event_id == event_id)
    if owner_user_id:
        q = q.filter(Document.owner_user_id == owner_user_id)
    existing = {d.file_name for d in q.all()}
    candidate = base
    while candidate in existing:
        candidate = f"{stem}({i}){dot}{ext}" if dot else f"{stem}({i})"
        i += 1
    return candidate


@router.post("/upload", response_model=DocumentOut, status_code=201)
async def upload_document(
    event_id: str,
    request: Request,
    file: UploadFile = File(...),
    document_category: str = Form(...),
    document_type: str = Form("Document"),
    description: str | None = Form(None),
    reference_id: str | None = Form(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    category = DocumentCategory(document_category)

    is_proposer = user.role_type == RoleType.PROPOSER
    owner_user_id = None
    team_name = None
    is_late = False
    visible_to_buyer = True
    phase = Phase.BID

    if category in SEALED_CATEGORIES:
        # Proposer submitting a sealed bid.
        if not is_proposer:
            raise HTTPException(403, "Only proposers may upload bid submittals.")
        if not is_approved_proposer(db, user, event):
            raise HTTPException(403, "Proposer is not approved for this event.")
        if not event_accepting_bids(event):
            raise HTTPException(
                403,
                "The event is not accepting submittals (closed, or late submissions disabled).",
            )
        part = (
            db.query(EventParticipant)
            .filter(
                EventParticipant.event_id == event_id,
                EventParticipant.user_id == user.id,
            )
            .first()
        )
        owner_user_id = user.id
        team_name = (part.team_name if part else None) or f"{user.first_name} {user.last_name}"
        close = as_utc(event.event_close_datetime)
        is_late = bool(close and utcnow() >= close)
        visible_to_buyer = False  # SEALED until close
        phase = Phase.BAFO if category == DocumentCategory.BAFO_SUBMITTAL else Phase.BID
    else:
        # Buyer-side RFP / pre-bid / post-bid / collaboration document.
        require(user, "documents.upload_rfp")
        if category == DocumentCategory.PRE_BID:
            phase = Phase.PRE_BID
        elif category == DocumentCategory.POST_BID:
            phase = Phase.POST_BID

    raw = await file.read()
    if not raw:
        raise HTTPException(400, "Empty file.")

    clean = _sanitize_filename(file.filename or "upload")
    clean = _unique_filename(db, event_id, owner_user_id, clean)

    doc = Document(
        event_id=event_id,
        uploaded_by=user.id,
        document_category=category,
        document_type=document_type,
        file_name=clean,
        file_path="",
        mime_type=file.content_type,
        reference_id=reference_id,
        description=description,
        is_late=is_late,
        phase=phase,
        visible_to_buyer=visible_to_buyer,
        owner_user_id=owner_user_id,
        team_name=team_name,
    )
    db.add(doc)
    db.flush()  # get doc.id for the storage key / AES AAD
    key, checksum, size = storage.save(doc.id, raw)
    doc.file_path = key
    doc.checksum_sha256 = checksum
    doc.file_size_bytes = size
    db.commit()
    db.refresh(doc)

    log_activity(
        db, action=ActivityAction.DOCUMENT_UPLOADED, actor_id=user.id, event_id=event_id,
        target_type="Document", target_id=doc.id,
        metadata={
            "category": category.value, "file_name": clean,
            "is_late": is_late, "sealed": visible_to_buyer is False,
        },
        request=request,
    )
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(
    event_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    docs = db.query(Document).filter(Document.event_id == event_id).all()
    sealed = bids_are_sealed(event)
    result = []

    for d in docs:
        if user.role_type == RoleType.PROPOSER:
            if d.owner_user_id == user.id:
                result.append(d)  # own submittals
            elif d.document_category in PROPOSER_VISIBLE_CATEGORIES and is_approved_proposer(
                db, user, event
            ):
                result.append(d)
            continue
        # Buyer-side roles:
        if d.document_category in SEALED_CATEGORIES:
            # Hidden entirely from buyer-side listing while sealed.
            if not sealed:
                result.append(d)
            continue
        result.append(d)
    return result


@router.get("/sealed-summary", response_model=list[SealedTeamSummary])
def sealed_summary(
    event_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Metadata-only view buyer-side roles get while bids are sealed:
    team name, file count, last upload time — never content."""
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    if user.role_type not in BUYER_SIDE_ROLES:
        raise HTTPException(403, "Buyer-side only.")

    bids = (
        db.query(Document)
        .filter(
            Document.event_id == event_id,
            Document.document_category.in_([c.value for c in SEALED_CATEGORIES]),
        )
        .all()
    )
    by_team: dict[str, dict] = {}
    for d in bids:
        team = d.team_name or "(unnamed team)"
        slot = by_team.setdefault(team, {"file_count": 0, "last": None})
        slot["file_count"] += 1
        ts = as_utc(d.upload_timestamp)
        if slot["last"] is None or (ts and ts > slot["last"]):
            slot["last"] = ts
    return [
        SealedTeamSummary(team_name=t, file_count=v["file_count"], last_upload_timestamp=v["last"])
        for t, v in sorted(by_team.items())
    ]


def _load_doc(db: Session, event_id: str, did: str) -> Document:
    doc = db.get(Document, did)
    if doc is None or doc.event_id != event_id:
        raise HTTPException(404, "Document not found.")
    return doc


@router.get("/{did}/download")
def download_document(
    event_id: str,
    did: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    doc = _load_doc(db, event_id, did)

    # The single gatekeeper — raises 403 + audits on any sealed-bid violation.
    assert_can_read_bid_content(db, user, event, doc, request)

    data = storage.load(doc.file_path, doc.id)
    log_activity(
        db, action=ActivityAction.DOCUMENT_DOWNLOADED, actor_id=user.id, event_id=event_id,
        target_type="Document", target_id=doc.id, metadata={"file_name": doc.file_name},
        request=request,
    )
    return Response(
        content=data,
        media_type=doc.mime_type or "application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{doc.file_name}"'},
    )


@router.post("/download-zip")
def download_zip(
    event_id: str,
    request: Request,
    ids: list[str],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bundle selected documents into a .zip, enforcing per-document access."""
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for did in ids:
            doc = _load_doc(db, event_id, did)
            assert_can_read_bid_content(db, user, event, doc, request)
            data = storage.load(doc.file_path, doc.id)
            prefix = f"{doc.team_name}/" if doc.team_name else ""
            zf.writestr(f"{prefix}{doc.file_name}", data)
            log_activity(
                db, action=ActivityAction.DOCUMENT_DOWNLOADED, actor_id=user.id,
                event_id=event_id, target_type="Document", target_id=doc.id,
                metadata={"file_name": doc.file_name, "via": "zip"}, request=request,
            )
    buf.seek(0)
    return Response(
        content=buf.read(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{event.event_number}_documents.zip"'},
    )


@router.delete("/{did}", status_code=204)
def delete_document(
    event_id: str,
    did: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = get_event_or_404(db, event_id)
    assert_event_visible(db, user, event)
    doc = _load_doc(db, event_id, did)

    if doc.document_category in SEALED_CATEGORIES:
        # Proposer may remove their own submittal only while the event is open.
        if doc.owner_user_id != user.id:
            raise HTTPException(403, "You may only delete your own submittals.")
        if not event_accepting_bids(event):
            raise HTTPException(403, "Submittals can only be changed while the event is open.")
    else:
        require(user, "documents.upload_rfp")

    storage.delete(doc.file_path)
    log_activity(
        db, action=ActivityAction.DOCUMENT_DELETED, actor_id=user.id, event_id=event_id,
        target_type="Document", target_id=doc.id, metadata={"file_name": doc.file_name},
        request=request,
    )
    db.delete(doc)
    db.commit()
    return Response(status_code=204)
