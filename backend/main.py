"""Missed-Call Rescue — FastAPI backend."""
import csv
import io
import datetime
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Depends, Form, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from config import is_dry_run, get_templates, FRONTEND_URL, NICHE
from database import get_db, init_db
from models import Lead, SmsLog, OptOut
from sms import send_sms
from notifications import notify_new_lead
from scheduler import start_scheduler

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)
log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    log.info("app.started", dry_run=is_dry_run(), niche=NICHE)
    yield
    log.info("app.shutdown")


app = FastAPI(title="Missed-Call Rescue", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3001"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "dry_run": is_dry_run(), "niche": NICHE}


# ── Twilio Voice Webhook (missed call detection) ─────────────────────────────

@app.post("/webhook/voice/status")
async def voice_status_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    """Twilio sends status callbacks here. We trigger SMS on 'no-answer' or 'busy'."""
    form = await request.form()
    call_status = form.get("CallStatus", "")
    caller = form.get("From", "")
    call_sid = form.get("CallSid", "")

    log.info("webhook.voice.status", status=call_status, caller=caller, sid=call_sid)

    if call_status in ("no-answer", "busy", "canceled") and caller:
        await _handle_missed_call(db, caller, call_sid)

    return Response(content="<Response/>", media_type="application/xml")


@app.post("/webhook/voice")
async def voice_webhook(request: Request, db: Session = Depends(get_db)):
    """Primary voice webhook — Twilio hits this when a call comes in.
    We return TwiML that rings, and the status callback handles missed calls."""
    form = await request.form()
    caller = form.get("From", "")
    log.info("webhook.voice.incoming", caller=caller)
    # Ring for 20s then hang up — status callback will fire with no-answer
    from config import BASE_URL
    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response>"
        f'<Dial timeout="20" action="{BASE_URL}/webhook/voice/status">'
        "</Dial>"
        "</Response>"
    )
    return Response(content=twiml, media_type="application/xml")


async def _handle_missed_call(db: Session, phone: str, call_sid: str):
    """Create lead and send initial auto-text."""
    # Check opt-out
    if db.query(OptOut).filter(OptOut.phone == phone).first():
        log.info("missed_call.opted_out", phone=phone)
        return

    # Deduplicate: don't re-create if same phone called in last 10 minutes
    recent = (
        db.query(Lead)
        .filter(Lead.phone == phone)
        .order_by(Lead.created_at.desc())
        .first()
    )
    if recent and (datetime.datetime.utcnow() - recent.created_at).total_seconds() < 600:
        log.info("missed_call.deduplicated", phone=phone, lead_id=recent.id)
        return

    lead = Lead(phone=phone, call_sid=call_sid, niche=NICHE, status="new")
    db.add(lead)
    db.commit()
    db.refresh(lead)

    templates = get_templates()
    send_sms(db, lead.id, phone, templates["initial"])
    lead.last_sms_at = datetime.datetime.utcnow()
    lead.status = "contacted"
    db.commit()

    log.info("missed_call.rescued", lead_id=lead.id, phone=phone)
    await notify_new_lead(lead.id, phone)


# ── Twilio SMS Webhook (inbound replies) ─────────────────────────────────────

@app.post("/webhook/sms")
async def sms_webhook(request: Request, db: Session = Depends(get_db)):
    """Handle inbound SMS replies."""
    form = await request.form()
    from_phone = form.get("From", "")
    body = (form.get("Body", "") or "").strip()

    log.info("webhook.sms.inbound", phone=from_phone, body=body)

    # STOP opt-out
    if body.upper() in ("STOP", "UNSUBSCRIBE", "CANCEL", "QUIT"):
        opt_out = OptOut(phone=from_phone)
        db.merge(opt_out)
        # Mark all leads as opted out
        db.query(Lead).filter(Lead.phone == from_phone).update({"opted_out": True})
        db.commit()
        log.info("opt_out.recorded", phone=from_phone)
        return Response(
            content='<Response><Message>You have been unsubscribed. You will not receive further messages.</Message></Response>',
            media_type="application/xml",
        )

    # Log inbound
    lead = db.query(Lead).filter(Lead.phone == from_phone).order_by(Lead.created_at.desc()).first()
    if lead:
        sms_log = SmsLog(
            lead_id=lead.id, phone=from_phone, message=body,
            direction="inbound", status="received",
        )
        db.add(sms_log)

        # Parse reply into lead details
        if not lead.details:
            lead.details = body
        else:
            lead.details += f"\n{body}"
        lead.replied_at = datetime.datetime.utcnow()
        lead.status = "replied"
        lead.updated_at = datetime.datetime.utcnow()
        db.commit()

        log.info("lead.reply", lead_id=lead.id, phone=from_phone)
        await notify_new_lead(lead.id, from_phone, body)

    return Response(content="<Response/>", media_type="application/xml")


# ── API: Leads ────────────────────────────────────────────────────────────────

@app.get("/api/leads")
def list_leads(
    status: str = "",
    page: int = 1,
    per_page: int = 50,
    db: Session = Depends(get_db),
):
    q = db.query(Lead).order_by(Lead.created_at.desc())
    if status:
        q = q.filter(Lead.status == status)
    total = q.count()
    leads = q.offset((page - 1) * per_page).limit(per_page).all()
    return {
        "leads": [_lead_dict(l) for l in leads],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@app.get("/api/leads/{lead_id}")
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).get(lead_id)
    if not lead:
        return {"error": "not found"}, 404
    messages = (
        db.query(SmsLog)
        .filter(SmsLog.lead_id == lead_id)
        .order_by(SmsLog.created_at.asc())
        .all()
    )
    return {
        "lead": _lead_dict(lead),
        "messages": [
            {
                "id": m.id,
                "direction": m.direction,
                "message": m.message,
                "status": m.status,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ],
    }


@app.get("/api/leads/export/csv")
def export_csv(db: Session = Depends(get_db)):
    leads = db.query(Lead).order_by(Lead.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "phone", "name", "address", "details", "status", "followup_count", "created_at"])
    for l in leads:
        writer.writerow([l.id, l.phone, l.name, l.address, l.details, l.status, l.followup_count, l.created_at.isoformat()])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"},
    )


# ── API: Test/Debug ──────────────────────────────────────────────────────────

@app.post("/api/test/missed-call")
async def test_missed_call(
    phone: str = Form(default="+15551234567"),
    db: Session = Depends(get_db),
):
    """Simulate a missed call for testing."""
    await _handle_missed_call(db, phone, f"test-{datetime.datetime.utcnow().timestamp()}")
    lead = db.query(Lead).filter(Lead.phone == phone).order_by(Lead.created_at.desc()).first()
    return {"ok": True, "lead_id": lead.id if lead else None, "dry_run": is_dry_run()}


def _lead_dict(l: Lead) -> dict:
    return {
        "id": l.id,
        "phone": l.phone,
        "name": l.name,
        "address": l.address,
        "details": l.details,
        "status": l.status,
        "followup_count": l.followup_count,
        "opted_out": l.opted_out,
        "created_at": l.created_at.isoformat() if l.created_at else None,
        "updated_at": l.updated_at.isoformat() if l.updated_at else None,
        "replied_at": l.replied_at.isoformat() if l.replied_at else None,
        "niche": l.niche,
    }
