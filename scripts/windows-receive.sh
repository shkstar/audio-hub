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
    # Retain only the latest anonymous counters in the user's runtime directory.
    if [[ "$line" =~ recv:\ ([0-9]+/[0-9]+)\ prot:\ ([0-9]+/[0-9]+/[0-9]+)\ tot:\ ([0-9]+) ]]; then
        printf '%s %s %s %s\n' "$BASHPID" "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}" > "$XDG_RUNTIME_DIR/audiohub-receive.stats" || :
    fi
    case "$line" in
        *'Waiting for Connection From a Client'*|*'Waiting for Peer'*|*'Peer Stopped'*|*'UDP WAITED MORE THAN 10 seconds'*|*'JackTrip Server Timed Out!'*) publish waiting ;;
        *'Received Connection from Peer!'*) publish connected ;;
    esac
done
