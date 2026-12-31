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

# Keep all simulated preferences away from installed audio settings.
h.local = Path(temp.name)
h.pref, h.off, h.choice, h.win_server = (
    h.local / n for n in ("pref", "off", "choice", "server")
)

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

with patch.object(h, "local", Path(temp.name)), patch.object(h, "run") as call:
    travel = "bluez_output.travel"
    rows = [
        dict(name=n, description="Travel headset", active_port=p)
        for n, p in [
            (h.bt, "unknown"),
            (travel, "headphone-output"),
            ("bluez_output.second", "headset-output"),
            ("bluez_output.tv", "speaker-output"),
            ("alsa_output.pci-demo", "analog-output-speaker"),
        ]
    ]
    ports = {r["name"] + ":playback_" + side for r in rows for side in ("FL", "FR")}
    graph = (ports, set(), set())
    call.return_value = h.json.dumps(rows)
    found = h.devices(graph)
    assert found == {
        "Bluetooth": h.bt,
        "Travel headset": travel,
        "Travel headset (2)": "bluez_output.second",
    }
    assert h.pick(found, "Auto", travel) == travel
    call.return_value = h.json.dumps(rows[::-1])
    assert h.devices(graph) == found
    ports.remove(travel + ":playback_FR")
    assert h.pick(h.devices(graph), "Travel headset", h.bt) is None
    assert h.pick(h.devices(graph), "Auto", travel) == h.bt
with (
    patch.object(h, "stop_shared") as stop,
    patch.object(h, "snapshot", return_value=graph),
):
    assert h.quiet_switch() == graph
    stop.assert_called_once()
    graph[2].update(h.pairs(h.bt, True))
    try:
        h.quiet_switch()
    except ValueError:
        pass
    else:
        raise AssertionError("Live microphone allowed a switch")
print("PASS: discovery, duplicate labels, unplug, microphone interlock")

with (
    patch.object(h, "stop_shared") as revoke,
    patch.object(h, "run", side_effect=OSError("service query unavailable")),
):
    try:
        h.locked("mic-off")
    except OSError:
        pass
    revoke.assert_called_once()
print("PASS: microphone release precedes fallible status queries")

# Simulate both panel processes under the same controller lock. No devices opened.
peer = h.runtime / "audiohub-windows-peer"
report = "report:100,0,0,0,0,1"
sim_edges = set(h.pairs(usb))
sim_graph = (set(), {h.source(usb) + ":capture_MONO"}, sim_edges)
muted = False


def reconnect():
    tmp = peer.with_suffix(".new")
    tmp.write_text("42 connected")
    stamp = (
        peer.stat().st_mtime_ns + 10000000 if peer.exists() else tmp.stat().st_mtime_ns
    )
    os.utime(tmp, ns=(stamp, stamp))
    tmp.replace(peer)


def simulate(*args):
    if args[0] == "systemctl":
        return "active"
    if args[1] == "get-default-sink":
        return usb
    if args[1] == "get-source-mute":
        return "Mute: yes" if muted else "Mute: no"
    raise AssertionError(args)


with (
    patch.object(h, "snapshot", return_value=sim_graph),
    patch.object(h, "devices", return_value=dev),
    patch.object(h, "monitor", return_value="connected"),
    patch.object(h, "network", return_value="Verified"),
    patch.object(h, "run", side_effect=simulate),
    patch.object(
        h, "start_live", side_effect=lambda g, s: sim_edges.update(h.pairs(s, True))
    ) as start,
    patch.object(h, "link"),
    patch.object(
        h,
        "stop_shared",
        side_effect=lambda: sim_edges.difference_update(h.pairs(usb, True)),
    ),
):
    reconnect()
    assert h.handle(report)["mic"] == "OFF"
    assert h.handle("mic-on")["mic_remembered"]
    assert start.call_count == 1
    sim_edges.difference_update(h.pairs(usb, True))
    assert h.handle("release")["mic"] == "OFF"
    assert h.handle(report)["mic"] == "OFF"
    assert h.handle("disconnect")["mic_remembered"]
    reconnect()
    assert h.handle("status")["mic"] == "OFF"
    assert h.handle("report:0")["mic"] == "OFF"
    assert h.handle(report)["mic"] == "ON"
    h.handle(report)
    assert start.call_count == 2
    sim_edges.difference_update(h.pairs(usb, True))
    reconnect()
    muted = True
    assert h.handle(report)["mic"] == "OFF"
    muted = False
    assert h.handle(report)["mic"] == "OFF"
    assert not h.handle("mic-off")["mic_remembered"]
    reconnect()
    assert h.handle(report)["mic"] == "OFF"
    assert start.call_count == 2
    h.handle("mic-on")
    assert not h.handle("select:Bluetooth")["mic_remembered"]
    h.choice.unlink()
    h.handle("mic-on")
    assert not h.handle("server:Windows")["mic_remembered"]
    assert start.call_count == 4
    import mac_stream as mac
    import unittest

    test = unittest.TestCase()
    owner = "a" * 64
    reconnect()
    ticket = h.handle(report)["mac_ticket"]
    assert mac.verify((ticket, owner, "manual")) == (usb, h.connection_id())
    (h.local / "resume-mac").write_text(h.mic_profile(usb) + " " + owner)
    test.assertRaises(ValueError, h.handle, "mic-on")
    assert not h.handle(report)["mac_resume"]
    reconnect()
    state = h.handle(report)
    assert state["mac_resume"] == owner and state["mic_target"] == "Mac"
    ticket = state["mac_ticket"]
    test.assertRaises(ValueError, mac.verify, (ticket, "b" * 64, "resume"))
    muted = True
    test.assertRaises(ValueError, mac.verify, (ticket, owner, "resume"))
    muted = False
    assert mac.verify((ticket, owner, "resume"))[0] == usb
    test.assertRaises(ValueError, mac.verify, (ticket, owner, "resume"))
    with (h.runtime / "audiohub-mac-stream.lock").open("a") as lock:
        h.fcntl.flock(lock, h.fcntl.LOCK_EX)
        h.mac_lease.write_text("test")
        assert h.handle(report)["mic"] == "ON"
        assert not h.handle("mic-off")["mic_remembered"]
        assert not h.mac_lease.exists()
    test.assertRaises(ValueError, mac.verify, (ticket, owner, "manual"))
    assert start.call_count == 4
    print(
        "PASS: Mac destination, mute, single route, reconnect, stale request and remote stop"
    )
print(
    "PASS: one-click preference, verified reconnect once, minimize, mute, OFF, headset and destination change"
)

# Only opt-in Bluetooth devices use the split mic route.
with patch.dict(h.cfg, {"isolated_mics": [h.bt]}):
    assert not h.isolated_mic(usb)
    assert h.mic_port(usb) == h.source(usb) + ":capture_MONO"
    tag = h.relay_name(h.bt)
    capture = (h.source(h.bt) + ":capture_MONO", tag + "Capture:input_MONO")
    ports = {h.mic_port(h.bt)}
    graph = (set(), ports, {capture})
    assert h.relay_ready(graph, h.bt)
    links = set(h.pairs(h.bt, True))
    graph[2].update(links)
    assert h.routes(graph, True) == links and h.status_for(links, h.bt, True) == "ON"
    graph[2].remove(capture)
    assert not h.relay_ready(graph, h.bt)
    graph[2].add(capture)
    graph[2].add((h.mic_port(h.bt), "unrelated:playback_FL"))
    assert not h.relay_ready(graph, h.bt)
    from unittest.mock import MagicMock

    one, two = MagicMock(), MagicMock()
    one.poll.return_value = two.poll.return_value = None
    with (
        patch.object(
            h,
            "snapshot",
            side_effect=[(set(), set(), set()), (set(), ports, {capture})],
        ),
        patch.object(h.sp, "Popen", side_effect=[one, two]) as launch,
        patch.object(h, "swb", return_value=True),
    ):
        h.open_relay(h.bt)
        first, last = launch.call_args_list
        assert h.source(h.bt) in first.args[0]
        assert "--target=0" in last.args[0]
        assert "node.autoconnect = false" in " ".join(last.args[0])
        assert last.kwargs["stdin"] is one.stdout
        one.stdout.close.assert_called_once()
        h.release()
        one.terminate.assert_called_once()
        two.terminate.assert_called_once()
    assert not h.held
print(
    "PASS: headset-only isolated relay, explicit target, safe shutdown and route validation"
)
