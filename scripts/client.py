import ctypes as c
import json
import os
import re
import subprocess as sp
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
k = c.WinDLL("kernel32", use_last_error=True)
k.OpenProcess.restype = c.c_void_p
k.OpenProcess.argtypes = [c.c_uint, c.c_int, c.c_uint]


def owner(pid, portnum=4466):
    api = c.windll.iphlpapi.GetExtendedUdpTable
    size = c.c_ulong()
    api(None, c.byref(size), False, 2, 1, 0)
    buf = c.create_string_buffer(size.value + 4096)
    size.value = len(buf)
    if api(buf, c.byref(size), False, 2, 1, 0):
        return False
    import socket
    import struct

    rows = struct.unpack_from("<I", buf)[0]
    return [
        p
        for _, port, p in struct.iter_unpack("<III", buf[4 : 4 + 12 * rows])
        if socket.ntohs(port & 65535) == portnum
    ] == [pid]


def managed():
    try:
        s = json.loads((ROOT / "session.json").read_text(encoding="utf-8-sig"))
        pid = int(s["client"])
        if not pid or not re.fullmatch("peer-[0-9a-f]{32}[.]log", s.get("peerLog", "")):
            return False
        h = c.c_void_p(k.OpenProcess(4096, False, pid))
        if not h:
            return False
        try:
            t = [c.c_ulonglong() for _ in range(4)]
            if not k.GetProcessTimes(h, *[c.byref(x) for x in t]) or t[
                0
            ].value + 504911232000000000 != int(s["ticks"]):
                return False
            if not owner(pid):
                return False
            return True
        finally:
            k.CloseHandle(h)
    except (OSError, ValueError, KeyError):
        return False


def stop():
    if not managed():
        return
    ps = os.environ["SystemRoot"] + r"\System32\WindowsPowerShell\v1.0\powershell.exe"
    sp.run(
        [
            ps,
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(ROOT / "EnsureClient.ps1"),
            "-StopOnly",
        ],
        stdin=sp.DEVNULL,
        stdout=sp.DEVNULL,
        stderr=sp.DEVNULL,
        timeout=12,
        check=True,
        creationflags=sp.CREATE_NO_WINDOW,
    )


def ensure():
    try:
        s = json.loads((ROOT / "session.json").read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        s = {}
    stale = []
    if s.get("client") and s.get("peerLog") and owner(int(s["client"])):
        stale = ["-StalePid", str(int(s["client"]))]
    ps = os.environ["SystemRoot"] + r"\System32\WindowsPowerShell\v1.0\powershell.exe"
    # A long-lived child may inherit a pipe and prevent communicate() from returning.
    with tempfile.TemporaryFile() as err:
        proc = sp.Popen(
            [
                ps,
                "-NoProfile",
                "-NonInteractive",
                "-File",
                str(ROOT / "EnsureClient.ps1"),
            ]
            + stale,
            stdin=sp.DEVNULL,
            stdout=sp.DEVNULL,
            stderr=err,
            creationflags=sp.CREATE_NO_WINDOW,
        )
        try:
            rc = proc.wait(timeout=12)
        except sp.TimeoutExpired:
            raise RuntimeError("Launcher still busy. Checking the current session.")
        if rc:
            err.seek(0)
            raise RuntimeError(
                err.read(512).decode(errors="replace").strip()[:115]
                or "Client did not start."
            )


def _verified_report():
    try:
        s = json.loads((ROOT / "session.json").read_text(encoding="utf-8-sig"))
        status = ROOT / "return-status.txt"
        fields = status.read_text().split()
        metrics = dict(x.split("=") for x in fields[1:])
        valid = (
            int(fields[0]) == int(s["client"])
            and -0.1 <= time.time() - status.stat().st_mtime < 5
            and int(metrics["packets"]) > 0
            and int(metrics["ageMs"]) < 1500
            and owner(s["bridge"], 4464)
            and owner(s["bridge"], 4467)
        )
        if valid:
            return metrics
    except (OSError, ValueError, KeyError, IndexError):
        pass
    return None


def verified_report():
    # The bridge atomically replaces its report while we poll it. Retry a
    # transient read or socket table change before declaring a lost return.
    for delay in (0, 0.025, 0.075):
        if delay:
            time.sleep(delay)
        fields = _verified_report()
        if fields is not None:
            return fields
    return None


def returning():
    return verified_report() is not None


def report():
    fields = verified_report() if managed() else None
    if fields is None:
        return "report:0"
    return "report:" + ",".join(
        str(int(fields[x]))
        for x in ("packets", "missing", "recovered", "empty", "trims", "sending")
    )


def playback(enable):
    gate = ROOT / "playback.allow"
    if enable:
        if not managed() or not returning():
            return  # Do not renew. The bridge enforces its original expiry.
        pid = json.loads((ROOT / "session.json").read_text(encoding="utf-8-sig"))[
            "client"
        ]
        token = str(int(pid))
        if gate.exists() and gate.read_text(encoding="ascii") == token:
            gate.touch()
        else:
            gate.write_text(token, encoding="ascii")
    else:
        gate.unlink(missing_ok=True)
