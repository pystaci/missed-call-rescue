"""SMS sending with queue/retry and rate limiting."""
import time
import threading
import datetime
from collections import deque

import structlog
from sqlalchemy.orm import Session

from config import (
    TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER,
    QUIET_HOURS_START, QUIET_HOURS_END, SMS_RATE_LIMIT_PER_MINUTE,
    is_dry_run,
)
from models import SmsLog

log = structlog.get_logger()

# Simple in-memory queue for SMS sends
_sms_queue: deque = deque()
_queue_lock = threading.Lock()
_send_timestamps: list[float] = []


def _is_quiet_hours() -> bool:
    hour = datetime.datetime.now().hour
    if QUIET_HOURS_START > QUIET_HOURS_END:
        return hour >= QUIET_HOURS_START or hour < QUIET_HOURS_END
    return QUIET_HOURS_START <= hour < QUIET_HOURS_END


def _check_rate_limit() -> bool:
    now = time.time()
    cutoff = now - 60
    _send_timestamps[:] = [t for t in _send_timestamps if t > cutoff]
    return len(_send_timestamps) < SMS_RATE_LIMIT_PER_MINUTE


def send_sms(db: Session, lead_id: int, to_phone: str, message: str) -> SmsLog:
    """Send an SMS or log dry-run. Returns the SmsLog entry."""
    sms_log = SmsLog(
        lead_id=lead_id,
        phone=to_phone,
        message=message,
        direction="outbound",
        status="queued",
    )
    db.add(sms_log)
    db.commit()
    db.refresh(sms_log)

    if _is_quiet_hours():
        sms_log.status = "deferred_quiet_hours"
        db.commit()
        log.info("sms.deferred.quiet_hours", phone=to_phone, lead_id=lead_id)
        # Queue for later
        with _queue_lock:
            _sms_queue.append(sms_log.id)
        return sms_log

    if is_dry_run():
        sms_log.status = "dry_run"
        db.commit()
        log.info("sms.dry_run", phone=to_phone, message=message, lead_id=lead_id)
        return sms_log

    if not _check_rate_limit():
        sms_log.status = "rate_limited"
        db.commit()
        log.warning("sms.rate_limited", phone=to_phone, lead_id=lead_id)
        with _queue_lock:
            _sms_queue.append(sms_log.id)
        return sms_log

    return _do_send(db, sms_log)


def _do_send(db: Session, sms_log: SmsLog) -> SmsLog:
    """Actually send via Twilio with retry on 429."""
    from twilio.rest import Client
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

    max_retries = 3
    for attempt in range(max_retries):
        try:
            msg = client.messages.create(
                body=sms_log.message,
                from_=TWILIO_FROM_NUMBER,
                to=sms_log.phone,
            )
            sms_log.status = "sent"
            sms_log.twilio_sid = msg.sid
            db.commit()
            _send_timestamps.append(time.time())
            log.info("sms.sent", phone=sms_log.phone, sid=msg.sid, lead_id=sms_log.lead_id)
            return sms_log
        except Exception as e:
            error_str = str(e)
            if "429" in error_str and attempt < max_retries - 1:
                wait = 2 ** attempt
                log.warning("sms.retry", phone=sms_log.phone, attempt=attempt, wait=wait)
                time.sleep(wait)
                continue
            sms_log.status = "failed"
            db.commit()
            log.error("sms.failed", phone=sms_log.phone, error=error_str, lead_id=sms_log.lead_id)
            return sms_log

    return sms_log


def process_queue(db: Session):
    """Process deferred/rate-limited messages. Called by scheduler."""
    if _is_quiet_hours():
        return

    with _queue_lock:
        batch = []
        while _sms_queue and len(batch) < 10:
            batch.append(_sms_queue.popleft())

    for sms_id in batch:
        sms_log = db.query(SmsLog).get(sms_id)
        if sms_log and sms_log.status in ("deferred_quiet_hours", "rate_limited"):
            if is_dry_run():
                sms_log.status = "dry_run"
                db.commit()
                log.info("sms.queue.dry_run", phone=sms_log.phone)
            elif _check_rate_limit():
                _do_send(db, sms_log)
            else:
                with _queue_lock:
                    _sms_queue.append(sms_id)
                break
