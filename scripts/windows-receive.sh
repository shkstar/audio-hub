#!/usr/bin/env bash
set -eu
state="${XDG_RUNTIME_DIR:?}/audiohub-windows-peer"
publish() {
    printf '%s %s\n' "$$" "$1" > "$state.$$"
    mv -f -- "$state.$$" "$state"
}
trap 'publish disconnected' EXIT
trap 'exit 130' INT TERM HUP
publish starting
while IFS= read -r line; do
    case "$line" in
        *'Waiting for Connection From a Client'*|*'Waiting for Peer'*|*'Peer Stopped'*|*'UDP WAITED MORE THAN 10 seconds'*|*'JackTrip Server Timed Out!'*) publish waiting ;;
        *'Received Connection from Peer!'*) publish connected ;;
    esac
done
