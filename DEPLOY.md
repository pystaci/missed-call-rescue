# Deploy — Missed-Call Rescue

Two-service app: FastAPI backend (port 4001) + Next.js frontend (port 3001).

## Environment (required)

Backend (.env):
- TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER (set DRY_RUN=true if missing)
- RESEND_API_KEY or SLACK_WEBHOOK_URL (optional)
- QUIET_HOURS_START=21, QUIET_HOURS_END=8
- DATABASE_URL (defaults to local SQLite)

Frontend (.env):
- NEXT_PUBLIC_API_URL (e.g. https://api.yourdomain.com)
- NEXT_PUBLIC_STRIPE_PAYMENT_LINK_URL (optional subscription CTA)

## Option A — Railway

- Create two services from GitHub repo: `backend/` (Dockerfile) and `frontend/` (Dockerfile)
- Set service ports: 4001 (backend), 3001 (frontend)
- Add env vars above; set `NEXT_PUBLIC_API_URL` on frontend to backend public URL

## Option B — Render

- Web Service 1: backend from `backend/Dockerfile`
- Web Service 2: frontend from `frontend/Dockerfile`
- Configure environment variables; set `NEXT_PUBLIC_API_URL`

## Option C — Vercel + Render

- Backend on Render (Dockerfile)
- Frontend on Vercel (Next.js project). Add `NEXT_PUBLIC_API_URL`

## Health Checks

- Backend: GET /health → 200
- API smoke: GET /api/leads; POST /api/test/missed-call
- Frontend: loads inbox at /

## Stripe Payment Link

- Create a $99/mo recurring product in Stripe
- Generate a Payment Link and set `NEXT_PUBLIC_STRIPE_PAYMENT_LINK_URL` on frontend
- After checkout, manually email onboarding steps (automate later)
