#!/usr/bin/env bash
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"

# Copy .env.example if no .env exists
if [ ! -f "$DIR/.env" ]; then
  cp "$DIR/.env.example" "$DIR/.env"
  echo "[setup] Created .env from .env.example — edit with your credentials"
fi

# Backend setup
echo "[backend] Setting up Python venv..."
cd "$DIR"
if [ ! -d "venv" ]; then
  python3 -m venv venv
fi
source venv/bin/activate
cd "$DIR/backend"
pip install -q -r requirements.txt

# Frontend setup
echo "[frontend] Installing Node dependencies..."
cd "$DIR/frontend"
npm install --silent 2>/dev/null

# Start backend
echo "[backend] Starting on port 4001..."
cd "$DIR/backend"
PYTHONDONTWRITEBYTECODE=1 uvicorn main:app --host 0.0.0.0 --port 4001 --reload &
BACKEND_PID=$!

# Start frontend
echo "[frontend] Starting on port 3001..."
cd "$DIR/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "=== Missed-Call Rescue MVP ==="
echo "Backend:  http://localhost:4001"
echo "Frontend: http://localhost:3001"
echo "Health:   http://localhost:4001/health"
echo ""
echo "Routes:"
echo "  POST /webhook/voice        — Twilio voice webhook"
echo "  POST /webhook/voice/status — Twilio status callback (missed call detection)"
echo "  POST /webhook/sms          — Twilio inbound SMS"
echo "  GET  /api/leads            — List leads"
echo "  GET  /api/leads/:id        — Lead detail"
echo "  GET  /api/leads/export/csv — CSV export"
echo "  POST /api/test/missed-call — Simulate missed call"
echo "  GET  /health               — Health check"
echo ""

cleanup() {
  echo "Shutting down..."
  kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
}
trap cleanup EXIT INT TERM

wait
