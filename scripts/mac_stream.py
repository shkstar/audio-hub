"""One selected Ubuntu headset to one Mac over an authenticated SSH pipe."""

import fcntl
import json
import os
import re
import select
import subprocess as sp
import sys
import time
import uuid
from contextlib import contextmanager

import hub_control as h


@contextmanager
def controls():
    with (h.runtime / "audiohub-controls.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def verify(request):
    ticket, owner, mode = request
    if not re.fullmatch("[0-9a-f]{64}", owner) or mode not in ("manual", "resume"):
        raise ValueError("Invalid request")
    state = h.locked("status")
    graph = h.snapshot()
    sink = h.pick(h.devices(graph), h.get_choice(), h.run("pactl", "get-default-sink"))
    session = h.connection_id()
    if (
        not ticket
        or ticket != state["mac_ticket"]
        or ticket != h.mac_ticket(sink, session)
        or not state["enabled"]
        or not state["live"]
        or not state["mic_available"]
        or state["mic"] != "OFF"
        or h.lease.exists()
        or h.routes(graph, True) != set()
        or h.run("pactl", "get-source-mute", h.source(sink)) != "Mute: no"
    ):
        raise ValueError("Route changed or unavailable")
    if mode == "resume":
        if state["mac_resume"] != owner:
            raise ValueError("Resume no longer authorized")
    elif state["mic_remembered"]:
        raise ValueError("Cancel saved route first")
    (h.runtime / "audiohub-mac-attempt").write_text(session)
    return sink, session


def stream(request):
    with controls():
        sink, _ = verify(request)
    ticket, owner, _ = request
    token = uuid.uuid4().hex
    cmd = [
        "setpriv",
        "--pdeathsig",
        "TERM",
        "pw-record",
        "--raw",
        "--rate=48000",
        "--format=s16",
        "--channels=1",
        "--latency=512",
        "--media-role=Communication",
        "--target",
        h.source(sink),
        "-P",
        "{ node.dont-fallback = true node.dont-reconnect = true node.dont-move = true }",
        "-",
    ]
    process = sp.Popen(cmd, stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.DEVNULL)
    try:
        # A dead SSH pipe or a slow consumer must never hold the device indefinitely.
        out = sys.stdout.fileno()
        os.set_blocking(out, False)
        live = False
        check = 0
        deadline = time.monotonic() + 5
        while h.read_marker(h.mac_lease) == token or not live:
            if ticket != h.mac_ticket(sink, h.connection_id()):
                return
            ready = select.select([process.stdout, sys.stdin], [], [], 1)[0]
            if sys.stdin in ready or not ready:
                return
            block = os.read(process.stdout.fileno(), 1920)
            if not block:
                return
            if time.monotonic() >= check:
                stamp, counts = json.loads(
                    (h.runtime / "audiohub-return.json").read_text()
                )
                if counts == "0" or not 0 <= time.monotonic() - stamp < 5:
                    return
                if h.run("pactl", "get-source-mute", h.source(sink)) != "Mute: no":
                    return
                if sink == h.bt and not h.swb():
                    if live or time.monotonic() > deadline:
                        return
                    time.sleep(0.1)
                    continue
                check = time.monotonic() + 0.6
            if not live:
                with controls():
                    if (
                        ticket != h.mac_ticket(sink, h.connection_id())
                        or h.lease.exists()
                        or h.routes(h.snapshot(), True) != set()
                    ):
                        return
                    saved = h.local / "resume-mac"
                    tmp = saved.with_suffix(".tmp")
                    tmp.write_text(h.mic_profile(sink) + " " + owner)
                    tmp.replace(saved)
                    h.mac_lease.write_text(token)
                    live = True
                block = b"AHM1" + block
            if h.read_marker(h.mac_lease) != token or os.write(out, block) != len(
                block
            ):
                return
    finally:
        process.terminate()
        try:
            process.wait(timeout=1)
        except sp.TimeoutExpired:
            process.kill()
            process.wait()
        with controls():
            if h.read_marker(h.mac_lease) == token:
                h.mac_lease.unlink(missing_ok=True)


if __name__ == "__main__":
    with (h.runtime / "audiohub-mac-stream.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if select.select([sys.stdin], [], [], 5)[0]:
            stream(json.loads(sys.stdin.buffer.readline(256)))
