"""Opt-in desktop endpoints. No audio files, physical input or default changes."""

import json
import math
import sys
import os
import subprocess as sp
import time
from array import array
from hub_room import HERE, PERIOD, FRAMES, SIZE, spawn

TEST = "Test tone"
NONE = "Choose…"
FLAGS = getattr(sp, "CREATE_NO_WINDOW", 0)


def windows(mode):
    return [
        os.environ["SystemRoot"] + r"\System32\WindowsPowerShell\v1.0\powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-File",
        str(HERE / "NativeAudio.ps1"),
        mode,
    ]


def pulse(kind):
    return json.loads(
        sp.check_output(
            ["pactl", "-f", "json", "list", kind],
            timeout=4,
            env=dict(os.environ, LC_ALL="C.UTF-8"),
            stderr=sp.PIPE,
        )
    )


def devices():
    inputs = {TEST: "test"}
    outputs = {NONE: None}

    def add(table, label, key):
        label = " ".join(label.split())[:58] or "Audio"
        name = label
        count = 1
        while name in table:
            count += 1
            name = f"{label} ({count})"
        table[name] = key

    if sys.platform == "darwin":
        data = sp.check_output(
            [sys.executable, str(HERE / "mac_audio.py"), "list"],
            timeout=8,
            stderr=sp.PIPE,
        )
        for source, label, index in json.loads(data):
            add(inputs if source else outputs, label, (label, index))
    elif os.name == "nt":
        for item in json.loads(
            sp.check_output(windows("list"), creationflags=FLAGS, timeout=8)
        ):
            add(inputs if item["source"] else outputs, item["name"], item["id"])
    else:
        sinks = pulse("sinks")
        for s in sinks:
            if s["name"].startswith(("bluez_output.", "alsa_output.")):
                add(outputs, s["description"], s["name"])
        for stream in pulse("sink-inputs"):
            prop = stream["properties"]
            app = prop.get("application.name", "")
            serial = prop.get("object.serial")
            sink = next(
                (x for x in sinks if str(x["index"]) == str(stream["sink"])), None
            )
            if not (app and serial and sink) or any(
                t in app.lower() for t in ("audio hub", "pw-cat", "pw-play", "jacktrip")
            ):
                continue
            add(inputs, app, (str(stream["index"]), serial, sink["name"]))
    return inputs, outputs


def launch(source, key):
    if sys.platform == "darwin":
        label, index = key
        args = [
            sys.executable,
            str(HERE / "mac_audio.py"),
            "share" if source else "play",
            label,
            str(index),
        ]
    elif os.name == "nt":
        args = windows("share" if source else "play") + [key]
    elif source:
        idx, serial, sink = key
        if key not in devices()[0].values():
            raise ValueError()
        args = [
            "parec",
            "--raw",
            "--client-name=Audio Hub",
            "--device=" + sink + ".monitor",
            "--monitor-stream=" + idx,
            "--rate=48000",
            "--channels=2",
            "--format=s16le",
            "--latency-msec=40",
        ]
    else:
        args = [
            "pw-play",
            "--raw",
            "--target",
            key,
            "--properties",
            '{ node.dont-reconnect = true node.dont-fallback = true application.name = "Audio Hub" }',
            "--rate",
            "48000",
            "--channels",
            "2",
            "--format",
            "s16",
            "--latency",
            "40ms",
            "-",
        ]
    return sp.Popen(
        args, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.DEVNULL, creationflags=FLAGS
    )


class Media:
    def __init__(self, node):
        self.node = node
        self.jobs = {}
        self.error = ""
        self.pending = {}

    def stop(self, source):
        job = self.jobs.pop(source, None)
        self.pending.pop(source, None)
        if job and job[1]:
            try:
                job[1].kill()
            except OSError:
                pass

    def request(self, source, key):
        self.stop(source)
        token = object()
        self.jobs[source] = [token, None]
        self.pending[source] = time.monotonic() + 9
        spawn(self.run, source, key, token, self.node.epoch)

    def run(self, source, key, token, epoch):
        n = self.node
        proc = None
        action = "source" if source else "output"

        def owned():
            return self.jobs.get(source, [None])[0] is token

        def active():
            return n.name in n.sources if source else n.output == n.name

        try:
            if key != "test":
                proc = launch(source, key)
                with n.lock:
                    if not owned():
                        return
                    self.jobs[source][1] = proc
                if (
                    not source
                    and (os.name == "nt" or sys.platform == "darwin")
                    and proc.stdout.read(1) != b"\x01"
                ):
                    raise ValueError()
                if proc.poll() != None:
                    raise ValueError()
            with n.lock:
                if not owned():
                    return
                if n.epoch != epoch:
                    raise ValueError()
                n.command(action, True)
            while owned() and not active():
                if n.epoch != epoch and not active():
                    raise ValueError()
                time.sleep(0.01)
            deadline = time.monotonic()
            index = 0
            while owned() and active():
                if proc and proc.poll() != None:
                    raise ValueError()
                if source:
                    if proc:
                        block = proc.stdout.read(SIZE)
                        if len(block) != SIZE:
                            raise ValueError()
                    else:
                        if index == 150:
                            time.sleep(0.45)
                            break
                        block = array(
                            "h",
                            (
                                int(600 * math.sin(math.tau * 400 * i / 48000))
                                for i in range(FRAMES)
                                for _ in range(2)
                            ),
                        ).tobytes()
                        index += 1
                    with n.lock:
                        if owned() and active():
                            n.send(block)
                else:
                    block = n.take()
                    if block and owned() and active():
                        proc.stdin.write(block)
                        proc.stdin.flush()
                if not source or not proc:
                    deadline = max(time.monotonic(), deadline + PERIOD)
                    time.sleep(max(0, deadline - time.monotonic()))
        except (ValueError, OSError, sp.SubprocessError):
            if owned():
                self.error = "Source busy or device unavailable. Check the selection."
        finally:
            with n.lock:
                if owned():
                    if active():
                        n.command(action, False)
                    self.stop(source)
            if proc:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
                proc.stdin.close()
                proc.stdout.close()

    def check(self):
        for source in list(self.jobs):
            active = (
                self.node.name in self.node.sources
                if source
                else self.node.output == self.node.name
            )
            if active:
                self.pending.pop(source, None)
            elif time.monotonic() > self.pending.get(source, 0):
                if source in self.pending:
                    self.error = "Endpoint did not start. Try again."
                self.stop(source)
