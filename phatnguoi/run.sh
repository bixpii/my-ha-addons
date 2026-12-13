#!/bin/sh
set -e

if [ -f /data/options.json ] && command -v jq >/dev/null 2>&1; then
    OCR_KEY="$(jq -r '.ocr_api_key // empty' /data/options.json)"
    export OCR_API_KEY="$OCR_KEY"
fi

export PORT=8080
export TZ="${TZ:-Asia/Ho_Chi_Minh}"

exec /app/phatnguoicheck
