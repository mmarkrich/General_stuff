# HECO Procurement Portal

A sealed-bid electronic procurement platform for Hawaiian Electric Company's
Renewable Acquisition Division — a replacement for PowerAdvocate (Wood Mackenzie
Sourcing Intelligence) that manages competitive RFP events under the Hawaiʻi PUC
Competitive Bidding Framework.

This repository is a **runnable MVP vertical slice** focused on the platform's
single most important regulatory requirement: **sealed-bid integrity** — proving
that HECO cannot access any proposal before the submission deadline, and giving
the Independent Observer (IO) the tools to verify it.

---

## What's implemented (this slice)

The end-to-end sealed-bid flow, enforced server-side:

1. **Auth & RBAC** — login, proposer self-registration, JWT sessions, account
   lockout, TOTP-MFA scaffolding, and the full role permission matrix
   (ADMIN, ECM, BUYER_REP, PROPOSER, IO, IE).
2. **Event lifecycle** — ECM/ADMIN create events; a server-clock scheduler
   auto-opens and auto-closes them (DRAFT → PENDING → OPEN → CLOSED).
3. **Documents** — ECM uploads RFP packages; approved proposers download them and
   upload sealed bid submittals. All blobs are **AES-256-GCM encrypted at rest**.
4. **🔒 Sealed-bid enforcement** — bid content is locked at the API layer until
   the close deadline. No buyer-side role can read it before then; buyers see
   metadata only (team, file count, last-upload time). Proposers see only their
   own bids and never each other.
5. **Audit trail** — an immutable activity log; blocked buyer attempts are
   recorded as `ACCESS_DENIED_SEALED_BID`.
6. **Sealed Bid Integrity Report (PDF)** — the IO-facing artifact for the PUC,
   proving zero buyer-side access to bid content before close.

**Stubbed for later** (consistent with the chosen scope): threaded Messaging,
BAFO multi-round bidding, post-bid collaboration, dashboard analytics. The data
model for these already exists; only the UI/endpoints are deferred.

---

## Sealed-bid integrity — how it's enforced

This is the heart of the system. Enforcement is **server-authoritative** and
checked at request time against the server clock — it never trusts the client or
the stored event status:

- `app/sealed_bid.py::bids_are_sealed()` returns true while
  `now < event_close_datetime`. While sealed, **every** content-serving path
  (`GET .../documents/{id}/download`, the zip endpoint, the document list) refuses
  bid content to ADMIN/ECM/BUYER_REP/IO/IE and writes an
  `ACCESS_DENIED_SEALED_BID` audit row.
- The lifecycle scheduler (`app/scheduler.py`) only updates *labels*. Even if it
  is paused, bids stay sealed because the gate re-checks the clock on every
  request.
- The IO can independently pull the audit log and generate the integrity report
  (`/audit-log/sealed-bid-report`) to confirm no buyer read a bid before close.

---

## Tech stack

| Layer    | This MVP (runs anywhere)                 | Production swap (per spec)        |
|----------|------------------------------------------|----------------------------------|
| Frontend | React + Vite + TypeScript + Tailwind     | same                             |
| Backend  | Python / FastAPI + SQLAlchemy            | same                             |
| Database | SQLite                                    | PostgreSQL (change one DSN)       |
| Storage  | Local filesystem, AES-256-GCM            | S3 / Azure Blob (swap `storage.py`) |
| Sessions | JWT (PyJWT)                               | + Redis refresh rotation          |

Swap points are isolated: the database is one line in `app/config.py`; file
storage is the three functions in `app/storage.py`.

---

## Running it

Requirements: Python 3.11+, Node 18+.

```bash
./dev.sh
```

Then open **http://localhost:5173**. The backend seeds demo data on first start.

Or run the two services manually:

```bash
# Backend  (http://localhost:8000, API docs at /docs)
cd backend
python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
./.venv/bin/uvicorn app.main:app --reload

# Frontend (http://localhost:5173)
cd frontend
npm install && npm run dev
```

### Demo accounts (password `Password1!` for all)

| Role                  | Email                          |
|-----------------------|--------------------------------|
| Administrator         | admin@hawaiianelectric.com     |
| ECM (buyer lead)      | ecm@hawaiianelectric.com       |
| Buyer Representative  | buyer@hawaiianelectric.com     |
| Independent Observer  | observer@puc.hawaii.gov        |
| Independent Engineer  | engineer@stantec.com           |
| Proposer — Sun Pacific| lana@sunpacific.com            |
| Proposer — Island Grid| kai@islandstorage.com          |

> MFA is disabled on seeded accounts for a frictionless demo; the TOTP flow is
> implemented in `app/routers/auth.py` and toggled per user.

### Try the sealed-bid flow

1. Sign in as **ECM** → open *IGP-2026-OAHU-001* (OPEN) → **Submittals**: bids are
   🔒 locked, only metadata shows.
2. **Audit Trail** tab → see any blocked buyer access attempts.
3. Sign in as **Sun Pacific** proposer → same event → **2. Upload Documents**:
   you see and can manage *your own* sealed bids only.
4. Sign in as **IO** → open *IGP-2025-MAUI-007* (CLOSED) → **Submittals**: bids are
   now unsealed, grouped by team, with the late submittal flagged in red.
5. **IO** → **Audit Trail** → **Sealed Bid Integrity Report (PDF)**.

---

## Tests

```bash
# Backend API enforcement (server must be running)
cd backend && ./.venv/bin/python test_sealed_bid.py     # 14 checks

# UI smoke test in a real browser (both servers running)
cd frontend && node e2e/smoke.mjs                         # 8 checks, writes screenshots/
```

---

## Project structure

```
backend/
  app/
    sealed_bid.py     # ← sealed-bid gatekeeper (the centerpiece)
    scheduler.py      # server-clock lifecycle transitions
    storage.py        # AES-256 encrypted blob storage
    pdf_report.py     # Sealed Bid Integrity Report
    rbac.py           # permission matrix
    models.py         # full data model (8 entities)
    routers/          # auth, events, participants, documents, audit, users
frontend/
  src/
    pages/            # Login, Register, Dashboard, CreateEvent, EventDetail
    tabs/             # Documents, Submittals, Status, Messaging, Audit, Setup
dev.sh                # start both services
```
