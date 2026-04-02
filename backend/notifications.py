"""Email and webhook notifications."""
import structlog
import httpx

from config import RESEND_API_KEY, NOTIFICATION_EMAIL, SLACK_WEBHOOK_URL, WEBHOOK_URL, FRONTEND_URL

log = structlog.get_logger()


async def notify_new_lead(lead_id: int, phone: str, details: str = ""):
    """Send notifications for a new captured lead."""
    await _send_email(lead_id, phone, details)
    await _send_slack(lead_id, phone, details)
    await _send_webhook(lead_id, phone, details)


async def _send_email(lead_id: int, phone: str, details: str):
    if not RESEND_API_KEY or RESEND_API_KEY.startswith("re_your"):
        log.info("email.skip.no_key", lead_id=lead_id)
        return

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {RESEND_API_KEY}"},
                json={
                    "from": "Missed Call Rescue <notifications@resend.dev>",
                    "to": [NOTIFICATION_EMAIL],
                    "subject": f"New Lead: {phone}",
                    "html": (
                        f"<h2>New missed-call lead</h2>"
                        f"<p><strong>Phone:</strong> {phone}</p>"
                        f"<p><strong>Details:</strong> {details or 'Awaiting reply'}</p>"
                        f"<p><a href='{FRONTEND_URL}/leads/{lead_id}'>View in inbox</a></p>"
                    ),
                },
            )
            log.info("email.sent", lead_id=lead_id, status=resp.status_code)
    except Exception as e:
        log.error("email.failed", lead_id=lead_id, error=str(e))


async def _send_slack(lead_id: int, phone: str, details: str):
    if not SLACK_WEBHOOK_URL:
        return
    try:
        async with httpx.AsyncClient() as client:
            await client.post(SLACK_WEBHOOK_URL, json={
                "text": f"New missed-call lead: {phone}\nDetails: {details or 'Awaiting reply'}\n{FRONTEND_URL}/leads/{lead_id}"
            })
            log.info("slack.sent", lead_id=lead_id)
    except Exception as e:
        log.error("slack.failed", lead_id=lead_id, error=str(e))


async def _send_webhook(lead_id: int, phone: str, details: str):
    if not WEBHOOK_URL:
        return
    try:
        async with httpx.AsyncClient() as client:
            await client.post(WEBHOOK_URL, json={
                "event": "new_lead",
                "lead_id": lead_id,
                "phone": phone,
                "details": details,
            })
            log.info("webhook.sent", lead_id=lead_id)
    except Exception as e:
        log.error("webhook.failed", lead_id=lead_id, error=str(e))
