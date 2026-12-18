#!/usr/bin/env sh
set -eu

OPTIONS="/data/options.json"
export DDNS_DOMAIN="$(jq -r '.ddns_domain // "ddns.bixpii.com"' "$OPTIONS")"
export PUBLIC_IP="$(jq -r '.public_ip // "129.221.183.197"' "$OPTIONS")"
export UPSTREAM_DNS="$(jq -r '.upstream_dns // "1.1.1.1"' "$OPTIONS")"
export ALLOW_FORWARD="$(jq -r '.allow_forward // true' "$OPTIONS")"
export ADMIN_USER="$(jq -r '.admin_user // "admin"' "$OPTIONS")"
export ADMIN_PASS="$(jq -r '.admin_pass // "admin123"' "$OPTIONS")"
export DNS_PORT="53"
export HTTP_PORT="80"
export DB_PATH="/data/vinaddns.db"

exec python3 /app/server.py
