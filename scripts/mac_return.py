"""Receive only the paired headset stream on a dedicated Mac virtual input."""

import hashlib
import json
import secrets
import select
import subprocess as sp
import threading
from array import array
from pathlib import Path

DEVICE = "BlackHole 16ch"
PREF = Path(__file__).with_name(".mac-return")


def output(sd):
    matches = [
        i
        for i, d in enumerate(sd.query_devices())
        if d["name"] == DEVICE
        and d["max_input_channels"] == 16
        and d["max_output_channels"] == 16
    ]
    if len(matches) != 1 or matches[0] == sd.default.device[1]:
        raise ValueError("Choose a separate output and install " + DEVICE)
    return sd.RawOutputStream(
        device=matches[0], samplerate=48000, channels=2, dtype="int16", blocksize=960
    )


def stereo(block):
    samples = array("h", block)
    pair = array("h", [0]) * (len(samples) * 2)
    pair[::2] = pair[1::2] = samples
    return pair.tobytes()


def receive(pipe, stream, cancelled):
    buf = bytearray()
    header = True
    while not cancelled.is_set():
        if not select.select([pipe], [], [], 7 if header else 2)[0]:
            break
        chunk = pipe.read(3840)
        if not chunk:
            break
        buf.extend(chunk)
        if header:
            if len(buf) < 4:
                continue
            if buf[:4] != b"AHM1":
                raise ValueError("Wrong audio protocol")
            del buf[:4]
            header = False
        while len(buf) >= 1920 and not cancelled.is_set():
            stream.write(stereo(buf[:1920]))
            del buf[:1920]


class Return:
    def __init__(self, command):
        self.command = command
        self.error = ""
        self.thread = None
        self.cancel = threading.Event()
        self.process = None
        self.attempt = None
        self.requested = None
        self.owner = PREF.read_text().strip() if PREF.is_file() else ""

    def choose(self, local):
        if local:
            key = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
            with PREF.open("x") as f:
                f.write(key)
            self.owner = key
        else:
            PREF.unlink(missing_ok=True)
            self.owner = ""
        self.error = ""

    def stop(self):
        self.requested = None
        self.cancel.set()
        process = self.process
        if process and process.poll() is None:
            process.kill()

    def sync(self, d, manual=False):
        ticket = d.get("mac_ticket")
        if not ticket or not d.get("live"):
            self.stop()
            if manual:
                self.error = "Check connection and update Audio Hub on Ubuntu."
            return
        if manual and ticket != self.requested:
            self.error = "Route changed. Check the destination and try again."
            return
        if self.thread and self.thread.is_alive():
            if self.attempt != ticket:
                self.stop()
            return
        if not self.owner or d.get("mic") != "OFF":
            return
        if not manual and (self.attempt == ticket or d.get("mac_resume") != self.owner):
            return
        self.attempt = ticket
        self.error = ""
        self.cancel = threading.Event()
        request = [ticket, self.owner, "manual" if manual else "resume"]
        self.thread = threading.Thread(
            target=self.run, args=(request, self.cancel), daemon=True
        )
        self.thread.start()

    def run(self, request, cancelled):
        try:
            import sounddevice as sd

            with output(sd) as device:
                if cancelled.is_set():
                    return
                p = self.process = sp.Popen(
                    self.command("mac_stream"),
                    stdin=sp.PIPE,
                    stdout=sp.PIPE,
                    stderr=sp.DEVNULL,
                    bufsize=0,
                )
                try:
                    if not cancelled.is_set():
                        p.stdin.write(json.dumps(request).encode() + b"\n")
                        receive(p.stdout, device, cancelled)
                finally:
                    p.kill()
                    p.wait()
                    p.stdout.close()
                    p.stdin.close()
                    self.process = None
            if not cancelled.is_set():
                self.error = "Mac mic stopped. Check the headset and connection."
        except (ImportError, ValueError, OSError):
            if not cancelled.is_set():
                self.error = "Mac mic needs sounddevice and a separate BlackHole 16ch."
        except Exception:  # noqa: BLE001 - optional PortAudio backend errors stay off the UI thread
            if not cancelled.is_set():
                self.error = "Cannot open the Mac mic. Check Core Audio and SSH."
