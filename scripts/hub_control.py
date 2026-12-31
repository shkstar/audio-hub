"""Shared user-session controller. Only the installed guard has elevated privileges."""

import fcntl
import hashlib
import json
import os
import re
import select
import subprocess as sp
import sys
import threading
import time
import uuid
from pathlib import Path

os.environ["LC_ALL"] = "C.UTF-8"
root = Path(__file__).resolve().parent
local = root.parent / ".local"
local.mkdir(mode=0o700, exist_ok=True)
cfg = json.loads((root / "local.json").read_text(encoding="utf-8-sig"))
wireless = cfg["bluetooth"]
wired = cfg["wired"]
usb = cfg["usb"]
runtime = Path(os.environ["XDG_RUNTIME_DIR"])
pref = local / "resume-receiver"
off = local / "playback-off"
choice = local / "headset-choice"
win_server = local / "windows-server"
unit = "audiohub-lan.service"
bt = cfg["bt"]
guard = "/usr/local/sbin/audiohub-guard"
held = []


def run(*a, timeout=3):
    return sp.check_output(a, timeout=timeout, text=True, stderr=sp.PIPE).strip()


def flag(path, value):
    if value:
        path.touch(mode=0o600)
    else:
        path.unlink(missing_ok=True)


def get_choice():
    return choice.read_text().strip() if choice.exists() else "Auto"


def snapshot():
    ins = set(run("pw-link", "-i").splitlines())
    outs = set(run("pw-link", "-o").splitlines())
    edges = set()
    port = ""
    for line in run("pw-link", "-ol").splitlines():
        if "|-> " in line:
            edges.add((port, line.split("|-> ", 1)[1].strip()))
        elif line and not line[0].isspace():
            port = line.strip()
    return ins, outs, edges


detected = {}


def headset(sink):
    name = sink.get("name", "")
    props = sink.get("properties", {})
    port = sink.get("active_port") or ""
    if not name.startswith(("bluez_output.", "alsa_output.")):
        return False
    if (
        name.startswith("alsa_output.")
        and not name.startswith("alsa_output.usb-")
        and "headphone" not in port
        and "headset" not in port
    ):
        return False
    tags = " ".join(
        [port, props.get("device.form_factor", ""), props.get("device.icon_name", "")]
    ).lower()
    return any(tag in tags for tag in ("headset", "headphone", "earbud", "earphone"))


def known(s):
    return (
        s in detected
        or s == bt
        or (
            usb.startswith("alsa_output.usb-")
            and s.startswith(usb)
            and s.endswith(".analog-stereo")
        )
    )


def source(s):
    if s.startswith("bluez_output."):
        return s.replace("bluez_output.", "bluez_input.", 1)
    if not s.startswith("alsa_output.usb-"):
        return "no-headset-mic"
    return (
        s.replace("alsa_output.", "alsa_input.", 1).rsplit(".", 1)[0] + ".mono-fallback"
    )


def isolated_mic(sink):
    # Opt in per headset without publishing hardware identifiers or changing
    # the normal USB and optimized Bluetooth paths.
    return bool(
        sink
        and sink.startswith("bluez_output.")
        and sink in cfg.get("isolated_mics", ())
    )


def relay_name(sink):
    return "AudioHubMic" + hashlib.sha256(sink.encode()).hexdigest()[:16]


def mic_port(sink):
    if isolated_mic(sink):
        return relay_name(sink) + ":output_MONO"
    return source(sink) + ":capture_MONO"


def relay_ready(g, sink):
    tag = relay_name(sink)
    return (
        mic_port(sink) in g[1]
        and {(a, b) for a, b in g[2] if b.startswith(tag + "Capture:")}
        == {(source(sink) + ":capture_MONO", tag + "Capture:input_MONO")}
        and all(
            b in ("AudioHubWindows:send_1", "AudioHubWindows:send_2")
            for a, b in g[2]
            if a == mic_port(sink)
        )
    )


def open_relay(sink):
    """Separate Bluetooth input and playback scheduling. No default endpoints."""
    name = relay_name(sink)
    graph = snapshot()
    if any(p.startswith((name + ":", name + "Capture:")) for p in graph[1] | graph[0]):
        raise ValueError("Microphone relay already in use")
    common = ["--raw", "--rate=48000", "--channels=1", "--format=s16", "--latency=256"]
    policy = (
        " node.dont-fallback = true node.dont-reconnect = true node.dont-move = true "
    )
    prefix = ["setpriv", "--pdeathsig", "TERM"]
    capture = sp.Popen(
        prefix
        + [
            "pw-record",
            *common,
            "--target",
            source(sink),
            "--media-role=Communication",
            "-P",
            "{ node.name = " + name + "Capture" + policy + "}",
            "-",
        ],
        stdin=sp.DEVNULL,
        stdout=sp.PIPE,
        stderr=sp.DEVNULL,
    )
    held.append(capture)
    try:
        playback = sp.Popen(
            prefix
            + [
                "pw-play",
                *common,
                "--channel-map=MONO",
                "--target=0",
                "-P",
                "{ node.name = "
                + name
                + " node.autoconnect = false"
                + policy
                + "media.role = Production }",
                "-",
            ],
            stdin=capture.stdout,
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
        )
        held.append(playback)
    finally:
        capture.stdout.close()
    for _ in range(25):
        if any(p.poll() is not None for p in held):
            break
        graph = snapshot()
        if any(a == mic_port(sink) for a, b in graph[2]):
            break
        if relay_ready(graph, sink) and (sink != bt or swb()):
            return
        time.sleep(0.1)
    raise ValueError("No verified Bluetooth microphone relay")


def pairs(s, m=False):
    if m:
        return [(mic_port(s), "AudioHubWindows:send_" + i) for i in "12"]
    return [
        ("AudioHubWindows:receive_" + str(i), s + ":playback_" + side)
        for i, side in enumerate(("FL", "FR"), 1)
    ]


def devices(g):
    # The control lock serializes alias updates across the two desktops.
    sinks = json.loads(run("pactl", "-f", "json", "list", "sinks"))
    detected.clear()
    aliases = local / "headset-aliases.json"
    try:
        names = json.loads(aliases.read_text())
    except (OSError, ValueError):
        names = {}
    result = {}
    changed = False
    for item in sinks:
        s = item["name"]
        if not all(s + ":playback_" + side in g[0] for side in ("FL", "FR")):
            continue
        if s == bt:
            name = wireless
        elif known(s):
            name = wired
        elif headset(item):
            detected[s] = True
            if s not in names:
                label = " ".join((item.get("description") or "Headphones").split())[:48]
                if not label or label == "(null)":
                    label = "Headphones"
                name = label
                number = 1
                while name in ("Auto", wired, wireless, *names.values()):
                    number += 1
                    name = f"{label} ({number})"
                names[s] = name
                changed = True
            name = names[s]
        else:
            continue
        result[name] = s
    if changed:
        tmp = aliases.with_suffix(".tmp")
        tmp.write_text(json.dumps(names))
        tmp.replace(aliases)
    return result


def pick(dev, want, default):
    if want != "Auto":
        return dev.get(want)
    if default in dev.values():
        return default
    return dev.get(wired) or dev.get(wireless) or next(iter(dev.values()), None)


def routes(g, m=False):
    result = set()
    for a, b in g[2]:
        if m and b.startswith("AudioHubWindows:send_"):
            if not (
                any(isolated_mic(x) and a == mic_port(x) for x in (*detected, bt))
                or a == source(bt) + ":capture_MONO"
                or any(a == source(x) + ":capture_MONO" for x in detected)
                or (
                    a.startswith(usb.replace("alsa_output.", "alsa_input."))
                    and a.endswith(".mono-fallback:capture_MONO")
                )
            ):
                return None
            result.add((a, b))
        if not m and a.startswith("AudioHubWindows:receive_"):
            if not known(b.rsplit(":", 1)[0]):
                return None
            result.add((a, b))
    return result


lease = runtime / "audiohub-mic-owner"
lease_id = None
gate = threading.RLock()


def read_marker(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def mic_profile(sink):
    # Store only a local identifier for this route, never a device name or audio.
    route = [sink, source(sink), win_server.exists(), cfg["peers"]]
    return hashlib.sha256(json.dumps(route, sort_keys=True).encode()).hexdigest()


def connection_id():
    # The monitor atomically replaces this file on a fresh handshake even
    # when the continuous receiver reuses its PID.
    try:
        with (runtime / "audiohub-windows-peer").open() as marker:
            peer = marker.read().strip()
            if re.fullmatch(r"[0-9]+ connected", peer):
                return f"{peer}:{os.fstat(marker.fileno()).st_mtime_ns}"
    except OSError:
        pass
    return ""


mac_lease = runtime / "audiohub-mac-live"
mac_epoch = runtime / "audiohub-mac-epoch"


def mac_running():
    if not read_marker(mac_lease):
        return False
    # A crashed streaming helper cannot keep an old Live badge on screen.
    with (runtime / "audiohub-mac-stream.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        mac_lease.unlink(missing_ok=True)
        return False


def stop_mac():
    # Invalidate even a pending request still opening a Core Audio endpoint.
    mac_lease.unlink(missing_ok=True)
    mac_epoch.write_text(uuid.uuid4().hex)


def mac_ticket(sink, session):
    if not sink or not session:
        return ""
    return hashlib.sha256(
        (mic_profile(sink) + session + read_marker(mac_epoch)).encode()
    ).hexdigest()


def forget_mic():
    stop_mac()
    (local / "resume-mac").unlink(missing_ok=True)
    (local / "resume-mic").unlink(missing_ok=True)


def remember_mic(sink, session):
    if not session or session != connection_id():
        raise ValueError("Connection changed. Microphone released.")
    (runtime / "audiohub-mic-attempt").write_text(session)
    tmp = local / "resume-mic.tmp"
    tmp.write_text(mic_profile(sink))
    tmp.replace(local / "resume-mic")


def resume_mic(g, sink, session):
    """Called under the shared control lock, only by a fresh Windows report."""
    attempted = runtime / "audiohub-mic-attempt"
    if not session or session == read_marker(attempted) or session != connection_id():
        return g
    if not sink or read_marker(local / "resume-mic") != mic_profile(sink):
        return g
    # Consume this handshake before starting. Never reopen on an ordinary
    # status poll, minimize, mute, failed profile negotiation or SSH restart.
    attempted.write_text(session)
    if (
        lease.exists()
        or routes(g, True) != set()
        or source(sink) + ":capture_MONO" not in g[1]
    ):
        return g
    if run("pactl", "get-source-mute", source(sink)) != "Mute: no":
        return g
    start_live(g, sink)
    if session != connection_id():
        release()
        raise ValueError("Peer changed. Microphone released.")
    return snapshot()


def release(token=None):
    global lease_id
    with gate:
        if token is not None and token != lease_id:
            return
        while held:
            p = held.pop()
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=0.5)
                except sp.TimeoutExpired:
                    p.kill()
                    p.wait()
        if lease_id and read_marker(lease) == lease_id:
            lease.unlink(missing_ok=True)
        lease_id = None


def swb():
    card = bt.replace("bluez_output.", "bluez_card.").replace(":", "_")
    if not cfg.get("swb"):
        return True
    for section in run("pactl", "list", "cards").split("Card #"):
        if "Name: " + card in section:
            return (
                "Active Profile: headset-head-unit" in section
                and any(
                    x.strip().startswith("headset-head-unit:")
                    and "LC3-SWB" in x
                    and "available: yes" in x
                    for x in section.splitlines()
                )
                and any(
                    x.strip() == "Active Profile: headset-head-unit"
                    for x in section.splitlines()
                )
            )
    return False


def watch(token, session):
    while token == lease_id:
        time.sleep(0.12)
        if (
            read_marker(lease) != token
            or read_marker(runtime / "audiohub-windows-peer") != session
            or any(p.poll() != None for p in list(held))
        ):
            release(token)
            return


def stop_shared():
    lease.unlink(missing_ok=True)
    release()
    for _ in range(15):
        if not routes(snapshot(), True):
            break
        time.sleep(0.08)


def quiet_switch():
    stop_shared()
    g = snapshot()
    if routes(g, True) != set() or lease.exists():
        raise ValueError("Cannot verify microphone off. Switch cancelled.")
    return g


def start_live(g, s):
    global lease_id
    if routes(g, True) != set():
        raise ValueError("Check existing microphone links")
    session = read_marker(runtime / "audiohub-windows-peer")
    if not session.endswith(" connected"):
        raise ValueError("Peer disconnected")
    try:
        if isolated_mic(s):
            open_relay(s)
        elif s.startswith("bluez_output."):
            # Request a real PipeWire input stream. All PCM goes directly to /dev/null.
            stream = sp.Popen(
                [
                    "setpriv",
                    "--pdeathsig",
                    "TERM",
                    "parec",
                    "--raw",
                    "--rate=48000",
                    "--channels=1",
                    "--format=s16le",
                    "--latency=512",
                    "--process-time=512",
                    "--device=" + source(s),
                    "--client-name=Audio Hub",
                    "--stream-name=Headset call mode",
                    "--property=media.role=Communication",
                ],
                stdin=sp.DEVNULL,
                stdout=sp.DEVNULL,
                stderr=sp.DEVNULL,
            )
            held.append(stream)
            for _ in range(28):
                if stream.poll() != None:
                    raise ValueError("Call mode stream failed")
                if swb() if s == bt else source(s) + ":capture_MONO" in snapshot()[1]:
                    break
                time.sleep(0.13)
            else:
                raise ValueError("Headset call mode unavailable")
            time.sleep(0.35)
        if read_marker(runtime / "audiohub-windows-peer") != session or run(
            "pactl", "get-source-mute", source(s)
        ).endswith("yes"):
            raise ValueError("Peer changed or microphone muted")
        graph = snapshot()
        if isolated_mic(s) and not relay_ready(graph, s):
            raise ValueError("Headset route changed")
        link(graph, s, True, True)
        lease_id = uuid.uuid4().hex
        lease.write_text(lease_id)
        threading.Thread(target=watch, args=(lease_id, session), daemon=True).start()
    except Exception:
        release()
        raise


def link(g, s, m, on):
    old = routes(g, m)
    if old is None:
        raise ValueError("Other routing detected. Check PipeWire.")
    if on and not s:
        raise ValueError("Selected headset unavailable")
    target = set(pairs(s, m)) if on else set()
    if old == target:
        if m and not on:
            release()
        return
    if m and on and old:
        raise ValueError("Turn microphone off first")
    if m and not on:
        release()
        old = routes(snapshot(), True)
        if old is None:
            raise ValueError("Other microphone routing")
    added = []
    removed = []
    try:
        for a, b in old - target:
            run("pw-link", "-d", a, b)
            removed.append((a, b))
        for a, b in sorted(target - old):
            if m:
                held.append(
                    sp.Popen(
                        ["setpriv", "--pdeathsig", "TERM", "pw-link", "-m", a, b],
                        stdin=sp.DEVNULL,
                        stdout=sp.DEVNULL,
                        stderr=sp.DEVNULL,
                    )
                )
            else:
                run("pw-link", a, b)
            added.append((a, b))
        time.sleep(0.16)
        if routes(snapshot(), m) != target or (
            m and any(p.poll() != None for p in held)
        ):
            raise ValueError("Link verification failed")
    except Exception:
        if m:
            release()
        else:
            for a, b in added:
                sp.run(["pw-link", "-d", a, b], capture_output=True, timeout=2)
            for a, b in removed:
                sp.run(["pw-link", a, b], capture_output=True, timeout=2)
        raise


def monitor():
    try:
        pid, state = (runtime / "audiohub-windows-peer").read_text().split()
        if (
            pid.isdigit()
            and b"windows-receive.sh" in Path("/proc", pid, "cmdline").read_bytes()
        ):
            return state
    except (OSError, ValueError):
        pass
    return "offline"


def confirm_peer(totals, peers):
    # Retry a short sampling stall once, but never trust a stale cached peer.
    before = totals()
    for delay in (0.16, 0.24):
        time.sleep(delay)
        after = totals()
        active = [ip for ip in peers if after.get(ip, 0) - before.get(ip, 0) > 5]
        if len(active) > 1:
            return ""
        if active:
            return peers[active[0]] + "  " + active[0]
        before = after
    return ""


def network():
    # Verify a new session against live counter deltas. Cache only for that monitor.
    cache = runtime / "audiohub-net-v3.json"
    now = time.monotonic()
    key = (runtime / "audiohub-windows-peer").read_text().strip()
    try:
        tag, stamp, label = json.loads(cache.read_text())
        if key == tag and 0 <= now - stamp < (8 if label else 2):
            return label
    except (OSError, ValueError):
        pass

    def totals():
        rows = run("sudo", "-n", guard, "status")
        return {
            ip: int(n)
            for ip, n in re.findall(
                r"ip saddr ([0-9.]+) .*?counter packets ([0-9]+)", rows
            )
        }

    label = ""
    try:
        label = confirm_peer(totals, cfg["peers"])
    except (OSError, sp.SubprocessError):
        pass
    cache.write_text(json.dumps([key, now, label]))
    return label


def status_for(edges, s, m):
    if edges is None:
        return "OTHER"
    if not edges:
        return "OFF"
    return "ON" if s and edges == set(pairs(s, m)) else "PARTIAL"


def handle(cmd):
    with (runtime / "audiohub-controls.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return locked(cmd)


def locked(cmd):
    # Revoke sharing even if the next service or device query fails.
    if cmd == "mic-off":
        try:
            forget_mic()
        finally:
            stop_shared()
    elif cmd == "release":
        release()
    mode = run("systemctl", "--user", "show", "-p", "ActiveState", "--value", unit)
    reporter = runtime / "audiohub-return.json"
    session = connection_id()
    windows_report = cmd.startswith("report:") and cmd != "report:0"
    if cmd.startswith("report:"):
        nums = cmd[7:]
        if not re.fullmatch(r"0|[0-9]{1,12}(,[0-9]{1,12}){4},[01]", nums):
            raise ValueError("Bad packet counters")
        reporter.write_text(json.dumps([time.monotonic(), nums]))
        cmd = "status"
    if cmd == "connect":
        reporter.unlink(missing_ok=True)
        run("systemctl", "--user", "start", "--no-block", unit)
        flag(pref, True)
        mode = "activating"
    if cmd == "disconnect":
        stop_mac()
        lease.unlink(missing_ok=True)
        release()
        run("systemctl", "--user", "stop", "--no-block", unit)
        flag(pref, False)
        mode = "deactivating"
    state = monitor()
    if mode == "inactive":
        state = "offline"
    if mode == "deactivating":
        state = "stopping"
    if mode == "failed":
        state = "failed"
    if mode in ("inactive", "failed") and state in ("offline", "failed"):
        flag(pref, False)
    if mode == "active" and not pref.exists():
        flag(pref, True)
    if mode in ("activating", "active") and state == "offline":
        state = "starting"
    net = network() if state == "connected" else ""
    health = ""
    sending = False
    try:
        stamp, counts = json.loads(reporter.read_text())
        if state == "connected" and 0 <= time.monotonic() - stamp < 5 and counts != "0":
            total, lost, recovered, empty, trims, sending = map(int, counts.split(","))
            health = f"{total:,} packets   /   {lost} missing   /   {recovered} recovered\n{empty} empty observations   /   {trims} trims"
    except (OSError, ValueError, TypeError):
        pass
    if health:
        try:
            stats = runtime / "audiohub-receive.stats"
            pid, buf, protocol, total = stats.read_text().split()
            if (
                read_marker(runtime / "audiohub-windows-peer") == pid + " connected"
                and 0 <= time.time() - stats.stat().st_mtime < 12
            ):
                low, high = map(int, buf.split("/"))
                loss = int(protocol.split("/")[0])
                health += f"\nPlayback   /   {loss} lost   /   {low} underruns   /   {high} overflows"
        except (OSError, ValueError):
            pass
    live = state == "connected" and bool(net) and bool(health)
    if cmd == "disconnect":
        reporter.unlink(missing_ok=True)
    if not live and lease.exists() and cmd not in ("connect", "disconnect"):
        lease.unlink(missing_ok=True)
    if held and not live:
        release()
    g = snapshot()
    dev = devices(g)
    want = get_choice()
    default = run("pactl", "get-default-sink")
    s = pick(dev, want, default)
    if lease.exists() and (
        not s
        or routes(g, True) != set(pairs(s, True))
        or (isolated_mic(s) and not relay_ready(g, s))
    ):
        g = quiet_switch()
    if held and (
        not s
        or state != "connected"
        or routes(g, True) != set(pairs(s, True))
        or any(p.poll() != None for p in held)
    ):
        release()
        g = snapshot()
    mac_saved = read_marker(local / "resume-mac")
    if mac_saved and s and not mac_saved.startswith(mic_profile(s) + " "):
        forget_mic()
    if mac_lease.exists() and (not live or not s or routes(g, True) != set()):
        stop_mac()
    saved = read_marker(local / "resume-mic")
    if saved and s and saved != mic_profile(s):
        forget_mic()
    if cmd in ("server:Windows", "server:Ubuntu"):
        forget_mic()
        g = quiet_switch()
        if routes(g) is None:
            raise ValueError(
                "Check existing playback links before changing playback destination"
            )
        flag(off, True)
        if routes(g):
            link(g, s, False, False)
        flag(win_server, cmd == "server:Windows")
    elif cmd == "play-on" and win_server.exists():
        raise ValueError("Playback is set to Windows")
    elif cmd.startswith("select:"):
        new = cmd.split(":", 1)[1]
        if new not in ("Auto", *dev):
            raise ValueError("Headset unavailable")
        forget_mic()
        g = quiet_switch()
        dev = devices(g)
        target = pick(dev, new, run("pactl", "get-default-sink"))
        if new != "Auto" and not target:
            raise ValueError("Headset disconnected")
        if routes(g) is None:
            raise ValueError("Check existing playback links")
        if routes(g):
            link(g, target, False, True)
        choice.write_text(new)
        want = new
        s = target
    elif cmd in ("play-off", "play-on", "mic-off", "mic-on"):
        m = cmd.startswith("mic")
        on = cmd.endswith("on")
        if on and not live:
            raise ValueError("Wait for a verified connection")
        if m and on:
            if not s or source(s) + ":capture_MONO" not in g[1]:
                raise ValueError("No matching microphone")
            if run("pactl", "get-source-mute", source(s)).endswith("yes"):
                raise ValueError("Headset muted. Unmute it first.")
        if m and on:
            if (local / "resume-mac").exists() or mac_lease.exists():
                raise ValueError("Turn off the Mac microphone first.")
            stop_mac()
            start_live(g, s)
            try:
                remember_mic(s, session)
            except Exception:
                release()
                raise
        else:
            link(snapshot(), s, m, on)
        if not m:
            flag(off, not on)
    elif cmd not in ("release", "status", "connect", "disconnect", "restore"):
        raise ValueError("Unsupported action")
    g = snapshot()
    if (
        live
        and s
        and cmd in ("status", "restore")
        and not off.exists()
        and not win_server.exists()
        and routes(g) is not None
        and routes(g) != set(pairs(s))
        and not routes(g, True)
    ):
        link(g, s, False, True)
        g = snapshot()
    if windows_report and live and mode == "active" and pref.exists() and saved:
        g = resume_mic(g, s, session)
    active = next((k for k, v in dev.items() if v == s), "Unavailable")
    mic_state = status_for(routes(g, True), s, True)
    if mic_state == "ON" and s == bt:
        if swb():
            active += " / LC3-SWB" if cfg.get("swb") else " / Call"
        else:
            stop_shared()
            forget_mic()
            raise ValueError("SWB lost. Microphone released.")
    mac_saved = read_marker(local / "resume-mac")
    mac_live = bool(mac_saved and mac_running() and live)
    ticket = mac_ticket(s, session) if live else ""
    return dict(
        mac_ticket=ticket,
        mac_resume=mac_saved.split(" ")[-1]
        if mac_saved
        and ticket
        and read_marker(runtime / "audiohub-mac-attempt") != session
        else "",
        mic_target="Mac" if mac_saved else "Windows 11",
        health=health,
        sending=bool(sending),
        receiver=mode,
        state=state,
        live=live,
        net=net,
        enabled=pref.exists(),
        desktop_server="Windows" if win_server.exists() else "Ubuntu",
        playback_requested=not off.exists() and not win_server.exists(),
        output=active,
        choice=want,
        devices=list(dev),
        play=status_for(routes(g), s, False),
        mic_available=bool(s and source(s) + ":capture_MONO" in g[1]),
        mic="ON" if mac_live else mic_state,
        mic_remembered=bool(mac_saved or read_marker(local / "resume-mic")),
        error="",
    )


def main():
    try:
        while select.select([sys.stdin], [], [], 14)[0]:
            line = sys.stdin.readline()
            if not line:
                break
            try:
                result = handle(line.strip())
            except Exception as e:
                result = {"error": str(e)[:150]}
            print(json.dumps(result), flush=True)
    finally:
        release()


if __name__ == "__main__":
    if "--restore" in sys.argv:
        handle("restore")
    else:
        main()
