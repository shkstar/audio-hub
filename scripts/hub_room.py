"""Desktop room. Desktop role is independent of SSH direction."""

import base64
import collections
import json
import os
import queue
import re
import socket
import subprocess as sp
import sys
import threading
import time
from array import array
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMES = 960
SIZE = FRAMES * 4
PERIOD = FRAMES / 48000


def spawn(fn, *args):
    t = threading.Thread(target=fn, args=args, daemon=True)
    t.start()
    return t


def path(test, client=False):
    if sys.platform == "darwin":
        folder = Path.home() / "Library/Caches/AudioHub"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    else:
        folder = Path(os.environ["XDG_RUNTIME_DIR"])
    name = "audiohub-lab" if test else "audiohub-native"
    return str(folder / (name + ("-client" if client else "") + ".sock"))


class Inbound:
    """One user-only Unix socket, reachable by an authenticated SSH helper."""

    def __init__(self, test=False, client=False):
        import fcntl

        self.name = path(test, client)
        self.guard = open(self.name + ".lock", "a")
        try:
            fcntl.flock(self.guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
            Path(self.name).unlink(missing_ok=True)
            self.sock = socket.socket(socket.AF_UNIX)
            self.sock.bind(self.name)
            os.chmod(self.name, 0o600)
            self.sock.listen(5)
            self.sock.settimeout(0.4)
        except Exception:
            self.guard.close()
            raise

    def close(self):
        if not self.guard.closed:
            self.sock.close()
            Path(self.name).unlink(missing_ok=True)
            self.guard.close()


def targets():
    path = HERE / "native.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8-sig"))["peers"]
    legacy = HERE / "local.json"
    if os.name == "nt" and legacy.exists():
        return [json.loads(legacy.read_text(encoding="utf-8-sig"))]
    return []


def encode(msg):
    return json.dumps(msg, separators=(",", ":")).encode() + b"\n"


def bridge(test, client=False):
    """SSH stdin/stdout to the local user's desktop. No invitation or token."""
    with socket.socket(socket.AF_UNIX) as sock:
        sock.connect(path(test, client))

        def upstream():
            try:
                while data := os.read(0, 16384):
                    sock.sendall(data)
            finally:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

        spawn(upstream)
        while data := sock.recv(16384):
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()


def ssh_args(test=False, cfg=None, invite=False):
    if cfg is None:
        cfg = targets()[0]
    alias, folder = cfg["ssh"], cfg["remote"]
    if (
        not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", alias)
        or not re.fullmatch(r"[a-zA-Z0-9_ ./-]+", folder)
        or ".." in folder.split("/")
        or folder.startswith("/")
    ):
        raise ValueError("Check SSH settings")
    ssh = (
        os.environ["SystemRoot"] + r"\System32\OpenSSH\ssh.exe"
        if os.name == "nt"
        else "ssh"
    )
    sub = cfg.get("code", "scripts")
    if sub not in ("native", "scripts"):
        raise ValueError("Invalid runtime folder")
    flag = (
        ("--test-invite" if test else "--invite")
        if invite
        else ("--probe" if test else "--join")
    )
    cmd = f'python3 -u "$HOME/{folder}/{sub}/hub_room.py" {flag}'
    return [
        ssh,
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
        cmd,
    ]


def remote(test=False, cfg=None, invite=False):
    return sp.Popen(
        ssh_args(test, cfg, invite),
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        stderr=sp.DEVNULL,
        creationflags=getattr(sp, "CREATE_NO_WINDOW", 0),
    )


class Wire:
    def __init__(self, stream, receive, closed):
        self.stream = stream
        self.receive = receive
        self.closed = closed
        self.last = time.monotonic()
        self.pending = queue.Queue(96)
        self.done = threading.Event()
        if isinstance(stream, socket.socket):
            self.reader = stream.makefile("rb")
        else:
            self.reader = stream.stdout

    def start(self):
        spawn(self.write)
        spawn(self.read)

    def send(self, *msg):
        if self.done.is_set():
            return
        try:
            self.pending.put_nowait(encode(msg))
        except queue.Full:
            self.close()

    def write(self):
        try:
            while not self.done.is_set():
                try:
                    packet = self.pending.get(timeout=0.5)
                except queue.Empty:
                    if time.monotonic() - self.last > 5:
                        break
                    continue
                if isinstance(self.stream, socket.socket):
                    self.stream.sendall(packet)
                else:
                    self.stream.stdin.write(packet)
                    self.stream.stdin.flush()
        except (OSError, ValueError):
            pass
        finally:
            self.close()

    def read(self):
        try:
            while not self.done.is_set():
                data = self.reader.readline(8192)
                if not data or not data.endswith(b"\n"):
                    break
                msg = json.loads(data)
                if not isinstance(msg, list) or not msg:
                    break
                self.last = time.monotonic()
                self.receive(self, *msg)
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            pass
        finally:
            self.close()
            self.reader.close()

    def close(self):
        if self.done.is_set():
            return
        self.done.set()
        try:
            if isinstance(self.stream, socket.socket):
                try:
                    self.stream.shutdown(socket.SHUT_RDWR)
                finally:
                    self.stream.close()
            else:
                self.stream.kill()
        except OSError:
            pass
        self.closed(self)


class Room:
    def __init__(self, test=False, listen=True):
        self.closed = threading.Event()
        self.wires = set()
        self.lock = threading.RLock()
        self.members = {}
        self.hub = self.output = None
        self.sources = set()
        self.epoch = 0
        self.inbound = Inbound(test) if listen else None
        if listen:
            spawn(self.accept)

    def attach(self, stream):
        with self.lock:
            w = Wire(stream, self.handle, self.leave)
            if self.closed.is_set():
                w.close()
            else:
                self.wires.add(w)
                w.start()
            return w

    def desktop(self):
        server, client = socket.socketpair()
        self.attach(server)
        return client

    def invite(self, cfg, test=False):
        while not self.closed.is_set():
            try:
                wire = self.attach(remote(test, cfg, True))
                wire.done.wait()
            except (OSError, ValueError, KeyError):
                return
            self.closed.wait(6)

    def accept(self):
        while not self.closed.is_set():
            try:
                sock, _ = self.inbound.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            self.attach(sock)

    def close(self):
        self.closed.set()
        if self.inbound:
            self.inbound.close()
        with self.lock:
            for w in list(self.wires):
                w.close()

    def announce(self):
        self.epoch += 1
        for w in list(self.members.values()):
            w.send(
                "state",
                self.epoch,
                list(self.members),
                self.hub,
                self.output,
                sorted(self.sources),
            )

    def leave(self, wire):
        with self.lock:
            self.wires.discard(wire)
            for name, w in list(self.members.items()):
                if wire is w:
                    del self.members[name]
                    self.sources.discard(name)
                    if self.hub == name:
                        self.hub = None
                    if self.output == name:
                        self.output = None
                    if not self.output or not self.hub:
                        self.sources.clear()
                    self.announce()
                    break

    def handle(self, wire, cmd, *args):
        with self.lock:
            if self.closed.is_set() or wire.done.is_set():
                return
            name = next((k for k, v in self.members.items() if v is wire), None)
            if cmd == "hello":
                label = args[0]
                if (
                    name
                    or label in self.members
                    or not re.fullmatch("[A-Za-z0-9 -]{1,24}", label)
                    or len(self.members) >= 6
                ):
                    wire.close()
                    return
                self.members[label] = wire
                self.announce()
                return
            if not name:
                raise ValueError()
            if cmd == "ping":
                wire.send("pong")
                return
            if args[0] != self.epoch and not (
                cmd in ("source", "output", "hub") and args[1] is False
            ):
                if cmd not in ("pcm", "mix"):
                    wire.send("retry")
                return
            if cmd in ("pcm", "mix"):
                dest = (
                    self.hub
                    if cmd == "pcm" and name in self.sources
                    else self.output
                    if cmd == "mix" and name == self.hub and self.sources
                    else None
                )
                if dest and len(args[1]) == SIZE * 4 // 3:
                    self.members[dest].send(cmd, self.epoch, name, args[1])
                return
            on = args[1] is True
            if cmd in ("hub", "output"):
                if not on and getattr(self, cmd) != name:
                    return
                setattr(self, cmd, name if on else None)
                # A changed destination must never inherit an active capture.
                self.sources.clear()
            elif cmd == "source":
                if on and self.hub and self.output:
                    self.sources.add(name)
                else:
                    self.sources.discard(name)
            else:
                raise ValueError()
            self.announce()


def mix(blocks):
    if len(blocks) == 1:
        return blocks[0]
    return array(
        "h",
        (sum(frame) // len(blocks) for frame in zip(*(array("h", b) for b in blocks))),
    ).tobytes()


class Node:
    """One desktop, identical routing engine for host and joining peers."""

    def __init__(self, name):
        self.name = name
        self.wire = None
        self.lock = threading.RLock()
        self.reset()
        self.rx = self.tx = self.mixed = self.trim = 0
        self.error = ""
        self.stopped = False
        spawn(self.clock)

    def reset(self):
        self.epoch = 0
        self.members = self.sources = ()
        self.hub = self.output = None
        self.buffers = {}
        self.playout = collections.deque(maxlen=32)
        self.ready = False
        self.prefill = 4
        self.last_frame = None
        self.starved = 0

    def connect(self, stream):
        with self.lock:
            self.reset()
            self.error = ""
            self.wire = Wire(stream, self.receive, self.lost)
            self.wire.send("hello", self.name)
            self.wire.start()

    def lost(self, w):
        with self.lock:
            if self.wire is w:
                self.wire = None
                self.reset()
                self.error = "Disconnected. Check the server and SSH."

    def disconnect(self):
        with self.lock:
            w, self.wire = self.wire, None
            self.reset()
            if w:
                w.close()

    def command(self, cmd, on):
        with self.lock:
            if self.epoch:
                self.wire.send(cmd, self.epoch, on)

    def send(self, block):
        with self.lock:
            if self.name in self.sources and len(block) == SIZE:
                if self.hub == self.name:
                    self.enqueue(self.name, block)
                else:
                    self.wire.send("pcm", self.epoch, base64.b64encode(block).decode())
                self.tx += 1

    def receive(self, w, cmd, *args):
        with self.lock:
            if w is not self.wire:
                return
            if cmd == "state":
                self.reset()
                self.epoch, self.members, self.hub, self.output, self.sources = args
            elif cmd == "retry":
                self.error = "Route changed. Check the destination and try again."
            elif cmd in ("pcm", "mix") and args[0] == self.epoch:
                data = base64.b64decode(args[2], validate=True)
                if len(data) != SIZE:
                    return
                if cmd == "pcm" and self.name == self.hub and args[1] in self.sources:
                    self.enqueue(args[1], data)
                elif cmd == "mix" and self.name == self.output and args[1] == self.hub:
                    self.enqueue(None, data)

    def enqueue(self, source, data):
        if source is not None:
            buf = self.buffers.setdefault(source, collections.deque(maxlen=32))
        else:
            buf = self.playout
            self.rx += 1
            now = time.monotonic()
            if self.last_frame and now - self.last_frame > PERIOD * 3:
                self.prefill = min(
                    12, max(self.prefill, round((now - self.last_frame) / PERIOD))
                )
            self.last_frame = now
        if len(buf) == buf.maxlen:
            self.trim += 1
        buf.append(data)

    def take(self):
        with self.lock:
            if len(self.playout) >= self.prefill or (
                self.playout and time.monotonic() - self.last_frame > 0.26
            ):
                self.ready = True
            if self.ready and self.playout:
                return self.playout.popleft()
            if self.ready:
                self.starved += 1
            self.ready = False
            return None

    def clock(self):
        tick = 0
        deadline = time.monotonic()
        while not self.stopped:
            with self.lock:
                if self.wire and tick % 40 == 0:
                    if time.monotonic() - self.wire.last > 5:
                        self.wire.close()
                    else:
                        self.wire.send("ping")
                if self.name == self.hub and self.wire:
                    blocks = [b.popleft() for b in self.buffers.values() if b]
                    if blocks:
                        block = mix(blocks)
                        if self.output == self.name:
                            self.enqueue(None, block)
                        else:
                            self.wire.send(
                                "mix", self.epoch, base64.b64encode(block).decode()
                            )
                        self.mixed += 1
            tick += 1
            deadline = max(deadline + PERIOD, time.monotonic())
            time.sleep(max(0, deadline - time.monotonic()))


def local(test=False):
    sock = socket.socket(socket.AF_UNIX)
    sock.connect(path(test))
    return sock


if __name__ == "__main__":
    if sys.argv[1] in ("--join", "--probe"):
        bridge(sys.argv[1] == "--probe")
    elif sys.argv[1] in ("--invite", "--test-invite"):
        bridge(sys.argv[1] == "--test-invite", True)
