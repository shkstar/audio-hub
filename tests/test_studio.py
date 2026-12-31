"""Private room with synthetic, memory-only sinks. No playback or capture APIs."""

import os
import subprocess as sp
import sys
import time
from pathlib import Path
from array import array
from contextlib import ExitStack

base = Path(__file__).resolve().parent
if not (base / "studio.py").exists():
    sys.path.insert(0, str(base.parent / "scripts"))
import hub_room as h


def until(fn, seconds=6):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if fn():
            return
        time.sleep(0.01)
    raise AssertionError(str(fn.__code__.co_firstlineno))


def probe():
    proc = None
    with ExitStack() as clean:
        if os.name == "nt":
            cmd = h.ssh_args(True)
            cmd[-1] = (
                cmd[-1]
                .replace("scripts/hub_room.py", "tests/test_studio.py")
                .replace("native/hub_room.py", "native/test_studio.py")
                .replace("--probe", "--host")
            )
            proc = sp.Popen(cmd, stdout=sp.PIPE, stdin=sp.PIPE)
            clean.callback(proc.kill)
            assert proc.stdout.readline().strip() == b"READY"
        else:
            room = h.Room(True)
            clean.callback(room.close)

        def node(name):
            n = h.Node(name)
            n.connect(h.remote(True) if proc else h.local(True))
            clean.callback(n.disconnect)
            until(lambda: n.epoch, 14)
            return n

        a = node("First")
        b = node("Second")
        c = node("Third")

        def set_role(n, role):
            until(lambda: a.epoch == b.epoch == c.epoch)
            stamp = n.epoch
            n.command(role, True)
            until(lambda: a.epoch == b.epoch == c.epoch and n.epoch > stamp)

        set_role(a, "hub")
        set_role(b, "output")
        set_role(c, "source")

        def sample(n):
            return array("h", [n, -n] * h.FRAMES).tobytes()

        def send(sink, src, other=None):
            data = []
            t = time.monotonic()
            orig = sink.rx
            for _ in range(55):
                src.send(sample(96))
                if other:
                    other.send(sample(48))
                time.sleep(h.PERIOD)
                item = sink.take()
                if item:
                    data.append(item)
            # Drain the bounded pipeline before measuring total delivery.
            while len(data) < 55 and time.monotonic() - t < 2.8:
                time.sleep(h.PERIOD)
                item = sink.take()
                if item:
                    data.append(item)
            print(
                "elapsed",
                round(time.monotonic() - t, 2),
                "rx",
                sink.rx - orig,
                "mix",
                a.mixed,
                b.mixed,
                "trims",
                a.trim,
                b.trim,
                c.trim,
            )
            assert len(data) == 55, len(data)
            assert sample(72 if other else 96) in data
            return len(data)

        print("single", send(b, c))
        assert not a.rx and not c.rx and a.mixed
        set_role(a, "source")
        print("dual", send(b, c, a))
        stamp = c.epoch
        set_role(b, "hub")
        assert not a.sources and not c.sources and not b.take()
        c.wire.send("pcm", stamp, h.base64.b64encode(sample(300)).decode())
        set_role(c, "output")
        assert c.output == c.name and not c.sources
        set_role(a, "source")
        print("transferred", send(c, a))
        assert b.mixed and c.rx
        b.disconnect()
        until(lambda: not a.hub and not c.sources)
        assert not c.take()
        b = node("Second")
        assert not b.hub and not b.sources
        print("PASS mixer, separate listener, invalidation, no capture resume")
        if proc:
            proc.stdin.close()
            assert proc.wait(timeout=6) == 0


if __name__ == "__main__":
    if "--host" in sys.argv:
        room = h.Room(True)
        try:
            print("READY", flush=True)
            sys.stdin.buffer.read(1)
        finally:
            room.close()
    else:
        probe()
