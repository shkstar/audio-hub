#!/usr/bin/env bash
# Foreground user-session receiver, started exclusively by the panel.
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
guard=/usr/local/sbin/audiohub-guard
[[ -S "${XDG_RUNTIME_DIR:?}/pipewire-0" && -x "$guard" && -s local.json ]]
exec 8>"$XDG_RUNTIME_DIR/audiohub-windows-pilot.lock"
flock -n 8 || exit 1
export PIPEWIRE_LATENCY=256/48000
command -v jacktrip >/dev/null
command -v pw-jack >/dev/null
cleanup() {
    trap '' TERM INT HUP
    sudo -n "$guard" close || echo 'Check receiver firewall cleanup.' >&2
}
trap 'exit 143' TERM INT HUP
delay=1
while true; do
    sudo -n "$guard" open
    trap cleanup EXIT
    sudo -n "$guard" status >/dev/null
    start=$SECONDS
    if pw-jack jacktrip -s -n 2 -D -z -J AudioHubWindows -r 2 -q 7 -I 5 --timeout 2>&1 | bash ./windows-receive.sh; then
        rc=0
    else
        rc=${PIPESTATUS[0]}
    fi
    case "$rc" in 126|127|130|143) exit 1 ;; esac
    if (( SECONDS - start > 15 )); then delay=1; fi
    sleep "$delay"
    if (( delay < 16 )); then delay=$((delay*2)); fi
done
