"""Background lifecycle scheduler.

Auto-transitions events on the server clock and releases the sealed-bid lock at
close. NOTE: this is a convenience layer for status/labels — it is NOT the
security boundary. `sealed_bid.bids_are_sealed()` independently re-checks the
clock on every content request, so bids stay sealed until close even if this
loop is paused.
"""

import asyncio
import logging

from .audit import log_activity
from .config import settings
from .database import SessionLocal
from .enums import ActivityAction, DocumentCategory, EventStatus
from .models import Document, RFPEvent
from .timeutil import as_utc, utcnow

log = logging.getLogger("scheduler")

TERMINAL = {EventStatus.DRAFT, EventStatus.CANCELED, EventStatus.COMPLETED}


def _tick_once() -> None:
    db = SessionLocal()
    try:
        now = utcnow()
        for event in db.query(RFPEvent).all():
            if event.status in TERMINAL:
                continue
            open_dt = as_utc(event.event_open_datetime)
            close_dt = as_utc(event.event_close_datetime)

            if (
                event.status in (EventStatus.PENDING, EventStatus.PRE_BID)
                and open_dt
                and now >= open_dt
                and (close_dt is None or now < close_dt)
            ):
                event.status = EventStatus.OPEN
                log_activity(
                    db, action=ActivityAction.EVENT_OPENED, event_id=event.id,
                    target_type="Event", target_id=event.id,
                    metadata={"by": "scheduler"}, commit=False,
                )

            if (
                event.status in (EventStatus.PENDING, EventStatus.PRE_BID, EventStatus.OPEN)
                and close_dt
                and now >= close_dt
            ):
                event.status = EventStatus.CLOSED
                log_activity(
                    db, action=ActivityAction.EVENT_CLOSED, event_id=event.id,
                    target_type="Event", target_id=event.id,
                    metadata={"by": "scheduler", "sealed_lock": "released"}, commit=False,
                )
                # Release the lock flag + mark late submittals.
                bids = (
                    db.query(Document)
                    .filter(
                        Document.event_id == event.id,
                        Document.document_category.in_(
                            [DocumentCategory.BID_SUBMITTAL.value,
                             DocumentCategory.BAFO_SUBMITTAL.value]
                        ),
                    )
                    .all()
                )
                for d in bids:
                    d.visible_to_buyer = True
                    if as_utc(d.upload_timestamp) and as_utc(d.upload_timestamp) > close_dt:
                        d.is_late = True
        db.commit()
    except Exception:  # never let the loop die silently
        log.exception("scheduler tick failed")
        db.rollback()
    finally:
        db.close()


async def run_scheduler(stop: asyncio.Event) -> None:
    while not stop.is_set():
        await asyncio.to_thread(_tick_once)
        try:
            await asyncio.wait_for(stop.wait(), timeout=settings.scheduler_interval_seconds)
        except asyncio.TimeoutError:
            pass
