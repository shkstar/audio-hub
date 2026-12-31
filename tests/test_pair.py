"""Cross-desktop smoke test. All samples generated and checked in memory."""

import sys
import time
from pathlib import Path
import subprocess as sp
from array import array

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from test_studio import until
import hub_room as h

PCM = array("h", [60, -60] * h.FRAMES).tobytes()


def receive(n):
    count = 0
    start = time.monotonic()
    largest = 0
    last = None
    deadline = start
    while time.monotonic() - start < 4.2 and count < 150:
        data = n.take()
        if data:
            assert data == PCM
            count += 1
            if last:
                largest = max(largest, time.monotonic() - last)
            last = time.monotonic()
        deadline += h.PERIOD
        time.sleep(max(0, deadline - time.monotonic()))
    print(
        "checked",
        count,
        "blocks; longest playout gap",
        round(largest * 1000),
        "ms; trims",
        n.trim,
        flush=True,
    )
    assert count == 150


def send(n):
    start = time.monotonic()
    for i in range(150):
        n.send(PCM)
        time.sleep(max(0, start + (i + 1) * h.PERIOD - time.monotonic()))


def role(n, act):
    before = n.epoch
    n.command(act, True)
    until(lambda: n.epoch > before)


def host():
    reverse = "--reverse" in sys.argv
    room = h.Inbound(True, True) if reverse else h.Room(True)
    n = h.Node("Ubuntu")
    try:
        if reverse:
            print("ready", flush=True)
            room.sock.settimeout(16)
            n.connect(room.sock.accept()[0])
        else:
            n.connect(h.local(True))
        until(lambda: n.epoch)
        role(n, "hub")
        if not reverse:
            print("ready", flush=True)
        until(lambda: n.output == "Windows", 16)
        role(n, "source")
        send(n)
        until(lambda: n.hub == "Windows")
        role(n, "output")
        until(lambda: "Windows" in n.sources)
        receive(n)
    finally:
        n.disconnect()
        room.close()


def client():
    cmd = h.ssh_args(True)
    cmd[-1] = (
        cmd[-1]
        .replace("scripts/hub_room.py", "tests/test_pair.py")
        .replace("native/hub_room.py", "native/test_pair.py")
        .replace("--probe", "--host")
    )
    reverse = "--reverse" in sys.argv
    room = None
    if reverse:
        cmd[-1] += " --reverse"
    proc = sp.Popen(cmd, stdout=sp.PIPE, stdin=sp.PIPE)
    n = h.Node("Windows")
    try:
        assert proc.stdout.readline().strip() == b"ready"
        if reverse:
            room = h.Room(True, listen=False)
            n.connect(room.desktop())
            h.spawn(room.invite, h.targets()[0], True)
        else:
            n.connect(h.remote(True))
        until(lambda: n.hub == "Ubuntu", 12)
        role(n, "output")
        until(lambda: "Ubuntu" in n.sources)
        receive(n)
        role(n, "hub")
        until(lambda: n.output == "Ubuntu")
        assert not n.sources
        role(n, "source")
        send(n)
        assert proc.wait(timeout=10) == 0
        print(proc.stdout.read().decode())
    finally:
        n.disconnect()
        if room:
            room.close()
        proc.kill()


if __name__ == "__main__":
    if "--host" in sys.argv:
        host()
    else:
        client()
