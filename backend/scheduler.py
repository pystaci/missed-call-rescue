"""Follow-up scheduler: sends followup_1 at 4h and followup_2 at 12h after initial SMS."""
import datetime
import structlog
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Lead, OptOut
from sms import send_sms, process_queue
from config import get_templates

log = structlog.get_logger()

scheduler = BackgroundScheduler()


def check_followups():
    """Check for leads needing follow-up messages."""
    db: Session = SessionLocal()
    try:
        templates = get_templates()
        now = datetime.datetime.utcnow()

        # Followup 1: 4 hours after initial
        leads_for_f1 = (
            db.query(Lead)
            .filter(
                Lead.followup_count == 0,
                Lead.opted_out == False,
                Lead.replied_at == None,
                Lead.last_sms_at != None,
                Lead.last_sms_at <= now - datetime.timedelta(hours=4),
            )
            .all()
        )

        for lead in leads_for_f1:
            if db.query(OptOut).filter(OptOut.phone == lead.phone).first():
                lead.opted_out = True
                db.commit()
                continue
            send_sms(db, lead.id, lead.phone, templates["followup_1"])
            lead.followup_count = 1
            lead.last_sms_at = now
            lead.status = "contacted"
            db.commit()
            log.info("followup.sent", lead_id=lead.id, followup=1)

        # Followup 2: 12 hours after initial
        leads_for_f2 = (
            db.query(Lead)
            .filter(
                Lead.followup_count == 1,
                Lead.opted_out == False,
                Lead.replied_at == None,
                Lead.last_sms_at != None,
                Lead.last_sms_at <= now - datetime.timedelta(hours=8),
            )
            .all()
        )

        for lead in leads_for_f2:
            if db.query(OptOut).filter(OptOut.phone == lead.phone).first():
                lead.opted_out = True
                db.commit()
                continue
            send_sms(db, lead.id, lead.phone, templates["followup_2"])
            lead.followup_count = 2
            lead.last_sms_at = now
            db.commit()
            log.info("followup.sent", lead_id=lead.id, followup=2)

    finally:
        db.close()


def process_sms_queue():
    db: Session = SessionLocal()
    try:
        process_queue(db)
    finally:
        db.close()


def start_scheduler():
    scheduler.add_job(check_followups, "interval", minutes=5, id="followups")
    scheduler.add_job(process_sms_queue, "interval", minutes=1, id="sms_queue")
    scheduler.start()
    log.info("scheduler.started")
