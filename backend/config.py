import os
from dotenv import load_dotenv

load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "")
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
NOTIFICATION_EMAIL = os.getenv("NOTIFICATION_EMAIL", "")
QUIET_HOURS_START = int(os.getenv("QUIET_HOURS_START", "21"))
QUIET_HOURS_END = int(os.getenv("QUIET_HOURS_END", "8"))
BASE_URL = os.getenv("BASE_URL", "http://localhost:4001")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3001")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./leads.db")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
NICHE = os.getenv("NICHE", "generic")
SMS_RATE_LIMIT_PER_MINUTE = int(os.getenv("SMS_RATE_LIMIT_PER_MINUTE", "30"))

NICHE_TEMPLATES = {
    "generic": {
        "initial": "Sorry we missed your call! Can you share your name and what you need? We'll get back to you ASAP. Reply STOP to opt out.",
        "followup_1": "Hi, just following up on your missed call. Still need help? Let us know! Reply STOP to opt out.",
        "followup_2": "Last check-in — we'd love to help. Reply with details or call us back anytime. Reply STOP to opt out.",
    },
    "hvac": {
        "initial": "Sorry we missed your call! What HVAC issue can we help with? (heating, cooling, maintenance) Reply STOP to opt out.",
        "followup_1": "Still having HVAC trouble? We can usually get someone out same-day. Reply with your address! Reply STOP to opt out.",
        "followup_2": "Last follow-up — let us know if you still need HVAC service. We're here to help! Reply STOP to opt out.",
    },
    "plumber": {
        "initial": "Sorry we missed your call! Is this a plumbing emergency? Share details and we'll prioritize. Reply STOP to opt out.",
        "followup_1": "Still need a plumber? We have availability today. Reply with your address! Reply STOP to opt out.",
        "followup_2": "Last check-in about your plumbing issue. Reply if you still need help! Reply STOP to opt out.",
    },
    "roofer": {
        "initial": "Sorry we missed your call! Need a roof inspection or repair? Share details and we'll get back to you. Reply STOP to opt out.",
        "followup_1": "Following up on your roofing inquiry. We offer free estimates — interested? Reply STOP to opt out.",
        "followup_2": "Last follow-up about your roof. Let us know if you'd like a free estimate! Reply STOP to opt out.",
    },
    "dentist": {
        "initial": "Sorry we missed your call! Looking to book an appointment? Reply with your preferred day/time. Reply STOP to opt out.",
        "followup_1": "Still looking for a dental appointment? We have openings this week! Reply STOP to opt out.",
        "followup_2": "Last reminder — we'd love to get you scheduled. Reply or call us back! Reply STOP to opt out.",
    },
    "spa": {
        "initial": "Sorry we missed your call! Interested in booking a treatment? Let us know what you're looking for. Reply STOP to opt out.",
        "followup_1": "Still interested in a spa appointment? We have availability this week! Reply STOP to opt out.",
        "followup_2": "Last follow-up — we'd love to pamper you. Reply to book! Reply STOP to opt out.",
    },
}


def is_dry_run() -> bool:
    """Check if we should run in dry-run mode (no real SMS/email sends)."""
    return not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER
                and not TWILIO_ACCOUNT_SID.startswith("your_"))


def get_templates() -> dict:
    return NICHE_TEMPLATES.get(NICHE, NICHE_TEMPLATES["generic"])
