#!/usr/bin/env bash
#
# replay_csv.sh — Replay measurements_2days.csv against the ingest API.
#
# Reads raw SHT11/light counts from the CSV and POSTs them to
# /api/readings, one row at a time. The ingest API performs the
# SHT11 conversion server-side and stores temp_c / humidity_pct.
#
# Each row is sent with the CSV's original `pc_timestamp` in the payload,
# so the API stores the readings at their real-world times (≈ 2 days
# spanning May 13-15 2026 in the bundled CSV). This preserves the time
# axis needed by the notebook's seasonal decomposition and SARIMA.
#
# If you'd rather have all rows tagged with the current wall-clock time
# (useful for a live Grafana "now-15m → now" demo), set USE_SERVER_TIME=1.
#
# Usage:
#   ./scripts/replay_csv.sh [URL] [INTERVAL_SECONDS]
#
# Examples:
#   ./scripts/replay_csv.sh                                        # localhost, 20s
#   ./scripts/replay_csv.sh http://localhost:8000/api/readings 5   # 5s cadence
#   ./scripts/replay_csv.sh http://<local_ip>:8000/api/readings    # remote API in the same LAN
#
# Press Ctrl-C to stop.

URL="${1:-http://localhost:8000/api/readings}"
INTERVAL="${2:-20}"
USE_SERVER_TIME="${USE_SERVER_TIME:-0}"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CSV="$SCRIPT_DIR/../measurements_2days.csv"

if [[ ! -f "$CSV" ]]; then
    echo "CSV not found: $CSV" >&2
    exit 1
fi

TOTAL=$(($(wc -l < "$CSV") - 1))

if [[ "$USE_SERVER_TIME" == "1" ]]; then
    TS_MODE="server-side (now)"
else
    TS_MODE="CSV pc_timestamp (original mote times)"
fi

echo "Replaying $TOTAL readings"
echo "  CSV:        $CSV"
echo "  Target:     $URL"
echo "  Interval:   ${INTERVAL}s"
echo "  Timestamp:  $TS_MODE"
echo
echo "Press Ctrl-C to stop."
echo

i=0
trap 'echo; echo "Stopped after $i readings sent."; exit 0' INT

# CSV columns (header):
#   pc_timestamp, count, humidity_raw, temperature_raw, photo_active_raw, total_solar_raw
while IFS=',' read -r pc_ts cnt hum_raw temp_raw photo total; do
    i=$((i + 1))

    # Strip possible trailing CR (if CSV ever came from Windows)
    total="${total%$'\r'}"

    if [[ "$USE_SERVER_TIME" == "1" ]]; then
        payload=$(printf '{"node_id":1,"count":%s,"temp_raw":%s,"humidity_raw":%s,"photo_active_raw":%s,"total_solar_raw":%s}' \
            "$cnt" "$temp_raw" "$hum_raw" "$photo" "$total")
    else
        # Use the CSV's own pc_timestamp so the API stores readings at their
        # real-world times. Pydantic's ensure_utc validator handles the naive
        # ISO string by tagging it as UTC.
        payload=$(printf '{"node_id":1,"count":%s,"temp_raw":%s,"humidity_raw":%s,"photo_active_raw":%s,"total_solar_raw":%s,"timestamp":"%s"}' \
            "$cnt" "$temp_raw" "$hum_raw" "$photo" "$total" "$pc_ts")
    fi

    code=$(curl -sS -m 5 -o /tmp/wsn_replay_resp.json -w '%{http_code}' \
        -X POST "$URL" \
        -H 'Content-Type: application/json' \
        --data "$payload" 2>/dev/null || echo "000")

    if [[ "$code" == "201" ]]; then
        printf '[%4d/%d] count=%s temp_raw=%s hum_raw=%s -> 201 OK\n' \
            "$i" "$TOTAL" "$cnt" "$temp_raw" "$hum_raw"
    else
        body=$(cat /tmp/wsn_replay_resp.json 2>/dev/null || echo '(no body)')
        printf '[%4d/%d] count=%s -> HTTP %s FAIL: %s\n' \
            "$i" "$TOTAL" "$cnt" "$code" "$body" >&2
    fi

    # Don't sleep after the very last row
    if (( i < TOTAL )); then
        sleep "$INTERVAL"
    fi
done < <(tail -n +2 "$CSV")

echo
echo "Done. Sent $i readings."
