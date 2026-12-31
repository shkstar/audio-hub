"""Common command loop for Windows and Ubuntu."""

import sys
import json
import os
import queue
import re
import subprocess as sp
import threading
import time
from pathlib import Path

base = Path(__file__).resolve().parent
windows = os.name == "nt"
if windows:
    import client
    from output_route import Route


def ssh_command(helper="hub_control"):
    if helper not in ("hub_control", "mac_stream"):
        raise ValueError("Invalid helper")
    if windows:
        cfg = json.loads((base / "local.json").read_text(encoding="utf-8-sig"))
    else:
        from hub_room import targets

        peers = targets()
        if not peers:
            raise FileNotFoundError("Configure scripts/native.json")
        cfg = peers[0]
    alias, folder = cfg["ssh"], cfg["remote"]
    if (
        not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", alias)
        or not re.fullmatch(r"[a-zA-Z0-9_ ./-]+", folder)
        or ".." in folder.split("/")
        or folder.startswith("/")
    ):
        raise ValueError("Invalid SSH alias or folder")
    return [
        os.environ["SystemRoot"] + r"\System32\OpenSSH\ssh.exe"
        if windows
        else "/usr/bin/ssh",
        "-T",
        "-o",
        "BatchMode=yes",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "ConnectTimeout=5",
        "-o",
        "ServerAliveInterval=3",
        "-o",
        "ServerAliveCountMax=2",
        alias,
        f'python3 -u "$HOME/{folder}/scripts/{helper}.py"',
    ]


def open_control():
    if windows or sys.platform == "darwin":
        args = ssh_command()
    else:
        args = ["/usr/bin/python3", "-u", str(base / "hub_control.py")]
    return sp.Popen(
        args,
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        stderr=sp.DEVNULL,
        text=True,
        encoding="utf-8",
        creationflags=sp.CREATE_NO_WINDOW if windows else 0,
    )


def exchange(p, cmd):
    timer = threading.Timer(9, p.kill)
    timer.daemon = True
    timer.start()
    try:
        p.stdin.write(cmd + "\n")
        p.stdin.flush()
        line = p.stdout.readline()
        if not line:
            raise IOError("Control unavailable")
        return json.loads(line)
    finally:
        timer.cancel()


def gate_request(state):
    if (
        state.get("enabled")
        and state.get("playback_requested")
        and state.get("play") == "ON"
        and state.get("state") in ("connected", "checking return")
    ):
        # Keep the existing timeout on an uncertain poll. Never authorize
        # a new stream or extend the lease without a verified live peer.
        return True if state.get("live") else None
    return False


def output_request(state):
    """Only explicit intent may release the default device to local speakers."""
    if state.get("enabled") is False or state.get("playback_requested") is False:
        return False
    if state.get("live") and state.get("play") == "ON":
        return True
    # Older receivers lack the preference flag. Trust OFF only on a live peer.
    if (
        "playback_requested" not in state
        and state.get("live")
        and state.get("play") == "OFF"
        and state.get("output") != "Unavailable"
    ):
        return False
    return None


class Controller:
    def __init__(self):
        self.events = queue.Queue()
        self.commands = queue.Queue()
        self.mac = None
        if sys.platform == "darwin":
            from mac_return import Return

            self.mac = Return(ssh_command)
        self.output = Route() if windows else None
        self.route_error = ""
        self.stopped = False
        self.proc = None
        self.attempt = 0
        self.note = ""
        self.pending = False
        self.last = None
        self.busy = False
        self.seen = 0

    def begin(self):
        threading.Thread(target=self.worker, daemon=True).start()

    def send(self, cmd):
        if (
            self.busy
            or self.pending
            or not self.seen
            or time.monotonic() - self.seen > 6
        ):
            return False
        if self.mac:
            if cmd == "mic-on" and self.mac.owner:
                self.mac.requested = (self.last or {}).get("mac_ticket")
                cmd = "mac-on"
            if cmd in ("disconnect", "mic-off", "release") or cmd.startswith(
                ("select:", "server:")
            ):
                self.mac.stop()
                self.mac.error = ""
        self.busy = True
        self.commands.put(cmd)
        return True

    def close(self):
        self.stopped = True
        if self.mac:
            self.mac.stop()
        if self.proc:
            self.proc.kill()

    def reconcile(self, d):
        if self.pending:
            return
        stop = not d["enabled"] and d["state"] in ("stopping", "offline", "failed")
        start = (
            d["enabled"] and d["state"] == "waiting" and d["mic"] in ("OFF", "MISSING")
        )
        if not (stop or start):
            if d["live"]:
                self.attempt = 0
            return
        if stop and not client.managed():
            return
        if time.monotonic() < self.attempt:
            return
        self.attempt = time.monotonic() + (5 if stop else 18)
        self.pending = True

        def act():
            try:
                if stop:
                    client.stop()
                else:
                    client.ensure()
                self.note = ""
            except Exception as e:
                self.note = str(e)[:110]
            finally:
                self.pending = False

        threading.Thread(target=act, daemon=True).start()

    def worker(self):
        while not self.stopped:
            p = None
            try:
                p = self.proc = open_control()
                cmd = "status"
                while not self.stopped:
                    request = client.report() if windows and cmd == "status" else cmd
                    if windows and cmd in ("play-off", "disconnect"):
                        client.playback(False)
                    if self.mac and cmd in ("release", "disconnect", "mic-off"):
                        self.mac.stop()
                    d = exchange(p, "status" if cmd == "mac-on" else request)
                    if self.mac:
                        if cmd == "release":
                            self.mac.attempt = d.get("mac_ticket")
                        else:
                            self.mac.sync(d, cmd == "mac-on")
                    if d.get("error") == "Bad packet counters":
                        raise IOError("Reloading receiver controls")
                    if d.get("state"):
                        if windows:
                            if d["live"] and not client.managed():
                                d["live"] = False
                                d["state"] = "unverified"
                            if d["live"] and not client.returning():
                                d["live"] = False
                                d["state"] = "checking return"
                            self.reconcile(d)
                        if d["live"]:
                            self.note = ""
                    if windows:
                        playing = gate_request(d)
                        if playing is False:
                            client.playback(False)
                        request_output = output_request(d)
                        if request_output is not None:
                            self.route_error = self.output.sync(request_output)
                        if playing:
                            client.playback(True)
                    self.events.put((cmd, d, time.monotonic()))
                    try:
                        cmd = self.commands.get(timeout=1.35)
                    except queue.Empty:
                        cmd = "status"
            except Exception as e:
                self.events.put(
                    (
                        "lost",
                        {
                            "error": "Check scripts/native.json and the Ubuntu SSH alias."
                            if self.mac
                            else "Reconnecting controls (" + type(e).__name__ + ")"
                        },
                    )
                )
            finally:
                if self.mac:
                    self.mac.stop()
                if windows:
                    try:
                        client.playback(False)
                    except OSError:
                        pass
                    # An SSH outage must never redirect private audio to speakers.
                if p and p.poll() is None:
                    p.kill()
                if p:
                    p.wait()
                self.proc = None
                while not self.commands.empty():
                    self.commands.get()
            time.sleep(1)

    def details(self):
        if not self.last or not self.seen or time.monotonic() - self.seen > 6:
            return "Waiting for control link"
        d = self.last
        return (
            "Linux receiver  ·  "
            + d.get("receiver", "unknown")
            + "\nWindows return  ·  "
            + ("verified" if d.get("health") else "idle or unverified")
            + "\n"
            + d.get("health", "")
        )

    def finished(self):
        if (
            not self.last
            or self.busy
            or self.pending
            or not self.seen
            or time.monotonic() - self.seen > 6
        ):
            return False
        return (
            not self.route_error
            and not self.last["enabled"]
            and self.last.get("receiver") in ("inactive", "failed")
            and self.last["mic"] == "OFF"
            and (not windows or not client.managed())
        )

    def view(self):
        while not self.events.empty():
            cmd, d, *received = self.events.get()
            if cmd not in ("status", "release"):
                self.busy = False
            if "state" in d:
                self.seen = received[0] if received else time.monotonic()
                self.last = d
            else:
                self.seen = 0
                self.note = d.get("error", "Unavailable")
                self.feedback = self.note
                self.until = time.monotonic() + 5
        if not self.last or not self.seen or time.monotonic() - self.seen > 6:
            return (
                ["CHECKING"] * 3,
                [None] * 3,
                "Checking controls",
                self.route_error or self.note,
                "Auto",
                [],
            )
        d = self.last
        live = d["live"]
        on = d["enabled"]
        net = (
            d["net"]
            if live
            else {
                "waiting": "Waiting for Windows",
                "connected": "Checking audio paths",
                "offline": "Disconnected",
                "unverified": "Check Windows",
            }.get(d["state"], d["state"].title())
        )
        values = ["ON" if live else ("WAITING" if on else "OFF"), d["play"], d["mic"]]
        actions = ["disconnect" if on else "connect", None, None]
        for i, k in enumerate(("play", "mic"), 1):
            if d[k] in ("ON", "PARTIAL"):
                actions[i] = k + "-off"
            elif live and d[k] == "OFF" and d["output"] != "Unavailable":
                if k != "mic" or d.get("mic_available", True):
                    actions[i] = k + "-on"
            if not live and values[i] == "ON":
                values[i] = "LINKED"
        if (
            d.get("mic_target") == "Mac"
            and d.get("mic_remembered")
            and d["mic"] == "OFF"
            and actions[0]
        ):
            actions[2] = "mic-off"
        if live and "sending" in d and ((d["play"] == "ON") != bool(d["sending"])):
            values[1] = "SYNCING"
        if self.busy or self.pending:
            actions = [None] * 3
        note = (
            self.feedback if time.monotonic() < getattr(self, "until", 0) else self.note
        )
        if self.mac and self.mac.error:
            note = self.mac.error
        if self.route_error:
            note = self.route_error
        if not note and d["state"] == "failed":
            note = "Receiver failed. Check LAN, guard and audio prerequisites."
        if not note:
            note = (
                "Output: " + d["output"] + ("   |   Applying..." if self.busy else "")
            )
        return values, actions, net, note, d["choice"], d["devices"]
