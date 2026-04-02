import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from database import Base


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String(20), nullable=False, index=True)
    name = Column(String(255), default="")
    address = Column(String(500), default="")
    details = Column(Text, default="")
    status = Column(String(50), default="new")  # new, contacted, replied, converted, opted_out
    followup_count = Column(Integer, default=0)
    opted_out = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    last_sms_at = Column(DateTime, nullable=True)
    replied_at = Column(DateTime, nullable=True)
    call_sid = Column(String(100), default="")
    niche = Column(String(50), default="generic")


class SmsLog(Base):
    __tablename__ = "sms_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    lead_id = Column(Integer, nullable=False, index=True)
    phone = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    direction = Column(String(10), default="outbound")  # outbound, inbound
    status = Column(String(50), default="queued")  # queued, sent, delivered, failed, dry_run
    twilio_sid = Column(String(100), default="")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class OptOut(Base):
    __tablename__ = "opt_outs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String(20), nullable=False, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
