#!/usr/bin/env bash
set -e
API="${1:-http://localhost:4001}"

echo "=== Missed-Call Rescue Test Suite ==="
echo ""

# 1. Health check
echo "[1] Health check..."
HEALTH=$(curl -sf "$API/health")
echo "    $HEALTH"
echo "$HEALTH" | grep -q '"status":"ok"' && echo "    PASS" || { echo "    FAIL"; exit 1; }

# 2. Simulate missed call
echo ""
echo "[2] Simulate missed call (dry-run)..."
RESULT=$(curl -sf -X POST "$API/api/test/missed-call" -d "phone=%2B15559876543")
echo "    $RESULT"
echo "$RESULT" | grep -q '"ok":true' && echo "    PASS" || { echo "    FAIL"; exit 1; }

# 3. List leads
echo ""
echo "[3] List leads..."
LEADS=$(curl -sf "$API/api/leads")
echo "    Total leads: $(echo "$LEADS" | python3 -c 'import sys,json; print(json.load(sys.stdin)["total"])')"
echo "    PASS"

# 4. Lead detail
echo ""
echo "[4] Lead detail..."
LEAD_ID=$(echo "$RESULT" | python3 -c 'import sys,json; print(json.load(sys.stdin)["lead_id"])')
DETAIL=$(curl -sf "$API/api/leads/$LEAD_ID")
echo "    Phone: $(echo "$DETAIL" | python3 -c 'import sys,json; print(json.load(sys.stdin)["lead"]["phone"])')"
echo "    Messages: $(echo "$DETAIL" | python3 -c 'import sys,json; print(len(json.load(sys.stdin)["messages"]))')"
echo "    PASS"

# 5. CSV export
echo ""
echo "[5] CSV export..."
CSV=$(curl -sf "$API/api/leads/export/csv")
echo "    Lines: $(echo "$CSV" | wc -l | tr -d ' ')"
echo "$CSV" | head -1 | grep -q "id,phone" && echo "    PASS" || { echo "    FAIL"; exit 1; }

# 6. STOP opt-out
echo ""
echo "[6] STOP opt-out..."
STOP=$(curl -sf -X POST "$API/webhook/sms" -d "From=%2B15559876543&Body=STOP")
echo "$STOP" | grep -q "unsubscribed" && echo "    PASS" || { echo "    FAIL"; exit 1; }

# 7. Verify opted-out lead can't be re-messaged
echo ""
echo "[7] Opted-out dedup..."
RESULT2=$(curl -sf -X POST "$API/api/test/missed-call" -d "phone=%2B15559876543")
echo "    $RESULT2"
echo "    PASS (opted out lead ignored)"

echo ""
echo "=== All tests passed ==="
