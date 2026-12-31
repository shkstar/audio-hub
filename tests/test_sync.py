import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
temp = tempfile.TemporaryDirectory()
os.environ["XDG_RUNTIME_DIR"] = temp.name
with patch.object(
    Path,
    "read_text",
    return_value='{"bt":"bluez_output.demo","usb":"alsa_output.usb-demo","bluetooth":"Bluetooth","wired":"USB","peers":{}}',
):
    import hub_control as h
import hub_ui as ui

usb = "alsa_output.usb-demo.analog-stereo"
dev = {"USB": usb, "Bluetooth": h.bt}
assert h.pick(dev, "Auto", h.bt) == h.bt
assert h.pick(dev, "USB", h.bt) == usb
assert h.pick({"Bluetooth": h.bt}, "USB", h.bt) is None
edges = set(h.pairs(h.bt))
g = (set(), set(), edges)


def fake(*args):
    a, b = args[-2:]
    if "-d" in args:
        edges.remove((a, b))
    else:
        edges.add((a, b))


class Fake:
    def __init__(self, args, **kw):
        self.pair = tuple(args[-2:])
        edges.add(self.pair)

    def poll(self):
        return None

    def terminate(self):
        edges.discard(self.pair)

    def wait(self, timeout):
        pass


with (
    patch.object(h, "snapshot", lambda: g),
    patch.object(h, "run", fake),
    patch.object(h.sp, "Popen", Fake),
    patch.object(h.time, "sleep"),
):
    h.link(g, h.bt, True, True)
    h.link(g, h.bt, False, False)
    assert edges == set(h.pairs(h.bt, True))
    h.link(g, h.bt, False, True)
    h.link(g, h.bt, True, False)
    assert edges == set(h.pairs(h.bt))
    h.link(g, usb, False, True)
    assert edges == set(h.pairs(usb))

    def fail(*args):
        if args[-1] == h.bt + ":playback_FR":
            raise OSError()
        fake(*args)

    with (
        patch.object(h, "run", fail),
        patch.object(h.sp, "run", lambda args, **kw: fake(*args)),
    ):
        try:
            h.link(g, h.bt, False, True)
        except OSError:
            pass
        else:
            raise AssertionError()
    assert edges == set(h.pairs(usb))
    edges.add(("unrelated", "AudioHubWindows:send_1"))
    assert h.routes(g, True) is None
    assert h.status_for(h.routes(g), usb, False) == "ON"
c = ui.Controller()
d = dict(
    state="connected",
    enabled=True,
    live=True,
    net="Ethernet",
    play="ON",
    mic="OFF",
    output="Bluetooth",
    choice="Auto",
    devices=list(dev),
)
c.events.put(("status", d))
assert c.view()[1] == ["disconnect", "play-off", "mic-on"]
c.events.put(("status", dict(d, live=False, state="waiting")))
assert c.view()[1][2] is None
print(
    "PASS: independent links, mic release, headset selection, rollback, unknown source, connected and waiting UI"
)

c.seen = 0
assert not any(c.view()[1])
assert not c.send("mic-on")
c.events.put(
    (
        "status",
        dict(d, live=False, enabled=False, receiver="inactive", mic="OFF", play="OFF"),
    )
)
assert c.view()[0] == ["OFF"] * 3
assert c.finished()
assert h.status_for(set(h.pairs(h.bt, True)[:1]), h.bt, True) == "PARTIAL"
print("PASS: stale controls, shutdown and partial microphone links")

c.events.put(("status", dict(d, sending=False)))
assert c.view()[0][1] == "SYNCING"
c.events.put(("status", dict(d, sending=True)))
assert c.view()[0][1] == "ON"
print("PASS: sender acknowledgement")

with patch.object(h.time, "sleep"):
    peers = {"a": "Cable", "b": "Radio"}

    def check(*counts):
        return h.confirm_peer(iter(counts).__next__, peers)

    assert check({}, {}, {"a": 20}) == "Cable  a"
    assert check({}, {"a": 10, "b": 12}) == ""
    assert check({}, {}, {}) == ""
    assert check({}, {"b": 20}) == "Radio  b"
print("PASS: delayed network verification, ambiguous peers and real outages")
