# Missed-Call Rescue MVP

Auto-text leads from missed calls. Captures details, sends follow-ups, and surfaces leads in a web inbox.

## Architecture

- **Backend**: Python FastAPI (port 4001) — Twilio webhooks, SMS queue, lead API
- **Frontend**: Next.js (port 3001) — inbox UI, lead detail, CSV export
- **Storage**: SQLite via SQLAlchemy
- **Notifications**: Resend email, Slack webhook, generic webhook

## Quick Start

```bash
# 1. Clone and enter
cd missed-call-rescue

# 2. Configure
cp .env.example .env
# Edit .env with your Twilio + Resend credentials
# Without credentials, the app runs in dry-run mode (logs SMS instead of sending)

# 3. Run both services
chmod +x run.sh && ./run.sh
```

## Twilio Number Configuration

1. Buy a number in Twilio console
2. Set up ngrok: `ngrok http 4001`
3. In Twilio phone number settings:
   - **Voice webhook**: `https://YOUR-NGROK.ngrok.io/webhook/voice` (POST)
   - **SMS webhook**: `https://YOUR-NGROK.ngrok.io/webhook/sms` (POST)
4. Set `TWILIO_FROM_NUMBER` in `.env` to your Twilio number

## Dry-Run Mode

If `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` are missing or set to placeholder values, the app runs in dry-run mode:
- SMS sends are logged but not actually sent
- All other features work normally
- Health endpoint shows `"dry_run": true`

## API Routes

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/webhook/voice` | Twilio voice webhook (incoming calls) |
| POST | `/webhook/voice/status` | Twilio status callback (missed call detection) |
| POST | `/webhook/sms` | Twilio inbound SMS (replies + STOP) |
| GET | `/api/leads` | List leads (filter by `?status=`) |
| GET | `/api/leads/:id` | Lead detail with message history |
| GET | `/api/leads/export/csv` | Download leads as CSV |
| POST | `/api/test/missed-call` | Simulate a missed call |

## SMS Flow

1. **Initial** (within 10s): Auto-text with niche-specific template
2. **Follow-up 1** (4h later): If no reply
3. **Follow-up 2** (12h later): Final check-in
4. **STOP**: Reply STOP/UNSUBSCRIBE/CANCEL/QUIT to opt out

## Niche Presets

Set `NICHE` in `.env`: `generic`, `hvac`, `plumber`, `roofer`, `dentist`, `spa`

## Testing

```bash
# Run automated test suite (backend must be running)
chmod +x test.sh && ./test.sh

# Manual test
curl http://localhost:4001/health
curl -X POST http://localhost:4001/api/test/missed-call -d "phone=+15551234567"
```

## Compliance

- STOP opt-out honored immediately, persisted in database
- Quiet hours: configurable via `QUIET_HOURS_START` / `QUIET_HOURS_END` (24h format)
- Rate limiting: configurable via `SMS_RATE_LIMIT_PER_MINUTE`
- All SMS sends logged with status tracking
- Deduplication: same phone won't trigger new lead within 10 minutes
