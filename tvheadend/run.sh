#!/bin/sh
set -e

if [ -f /data/options.json ] && command -v jq >/dev/null 2>&1; then
    TZ_VAL="$(jq -r '.tz // "Asia/Ho_Chi_Minh"' /data/options.json)"
    export TZ="$TZ_VAL"

    jq -r '.init_commands[]? // empty' /data/options.json | while IFS= read -r cmd; do
        if [ -n "$cmd" ]; then
            echo "[ha-run] Running init command: $cmd"
            sh -c "$cmd"
        fi
    done
else
    export TZ="${TZ:-Asia/Ho_Chi_Minh}"
fi

mkdir -p /media/tvheadend /share/tvheadend
if [ ! -L /recordings ]; then
    rm -rf /recordings
    ln -s /media/tvheadend /recordings
fi

exec /init
