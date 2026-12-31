"""Native Audio Hub preview, deliberately separate from the installed session."""

import os
import runpy
import sys
import socket
import time
from dataclasses import dataclass
import presentation as ui
import hub_audio as audio
from hub_room import Node, Room, HERE, remote, Inbound, targets, spawn


@dataclass(frozen=True)
class DesktopView(ui.View):
    menus: tuple

    def switch(self, i):
        on = self.values[i] == "ON"
        if i == 0 and on and self.status in ("Joining", "Offline"):
            return (
                "Retrying" if self.status == "Offline" else "Joining",
                ui.WARM,
                "switch-on",
            )
        return (
            "On" if on else "Off",
            (ui.WARM if i == 3 else ui.BLUE) if on else "#909bac",
            "switch-on" if on else "switch-off",
        )


class Desktop:
    rows = (
        "Connection",
        "Mix here",
        "Listen here",
        "Share audio",
        "Source",
        "Output",
        "Room role",
    )
    icons = ("link", "mix", "speaker", "share", "audio", "headset", "link")
    busy = False

    def __init__(self):
        self.c = self
        self.linux = sys.platform.startswith("linux")
        self.mac = sys.platform == "darwin"
        self.name = "Ubuntu" if self.linux else "Mac" if self.mac else "Windows"
        self.settings = HERE / ".native-role"
        self.mode = "Server" if self.linux else "Client"
        try:
            saved = self.settings.read_text().strip()
            if saved in ("Server", "Client"):
                self.mode = saved
        except OSError:
            pass
        self.waiting = False
        self.role = self.name + "  ·  Hub preview"
        self.n = Node(self.name)
        self.media = audio.Media(self.n)
        self.room = None
        self.closing = False
        self.expanded = False
        self.catalog = ({audio.TEST: "test"}, {audio.NONE: None})
        self.selected = ["test", None]
        self.scanning = False
        self.scan_due = 0
        self.attempt = 0
        self.connecting = False
        self.stamp = 0
        self.want_connection = False

    def begin(self):
        self.want_connection = True
        self.join()

    def scan(self):
        try:
            fresh = audio.devices()
            with self.n.lock:
                for i, key in enumerate(self.selected):
                    if key not in fresh[i].values():
                        if (i == 0) in self.media.jobs:
                            self.stop_media(i == 0)
                        self.selected[i] = "test" if i == 0 else None
                        self.media.error = (
                            "Device removed. Choose a device to continue."
                        )
                self.catalog = fresh
        except Exception:
            self.media.error = (
                "Mac audio needs sounddevice. Room controls remain available."
                if self.mac
                else "Could not refresh local audio devices."
            )
        finally:
            self.scanning = False

    def join(self):
        self.attempt += 1
        attempt = self.attempt
        self.n.error = ""
        self.connecting = True
        self.stamp = time.monotonic()

        mode = self.mode

        def attach():
            room = None
            try:
                peers = targets()
                if mode == "Server":
                    room = Room(listen=os.name != "nt")
                    stream = room.desktop()
                    for peer in peers:
                        spawn(room.invite, peer)
                elif peers:
                    stream = remote(cfg=peers[0])
                elif os.name != "nt":
                    inbound = Inbound(client=True)
                    try:
                        self.waiting = True
                        while attempt == self.attempt:
                            try:
                                stream, _ = inbound.sock.accept()
                                break
                            except socket.timeout:
                                continue
                        else:
                            return
                    finally:
                        if attempt == self.attempt:
                            self.waiting = False
                        inbound.close()
                else:
                    raise ValueError("Missing SSH settings")
                with self.n.lock:
                    if attempt != self.attempt:
                        if room:
                            room.close()
                        if isinstance(stream, socket.socket):
                            stream.close()
                        else:
                            stream.kill()
                        return
                    self.room = room
                    self.n.connect(stream)
            except Exception:
                if room:
                    room.close()
                if attempt == self.attempt:
                    self.connecting = False
                    self.n.error = (
                        "Check the other window and SSH. Only one preview per desktop."
                    )

        spawn(attach)

    def leave(self):
        self.attempt += 1
        self.connecting = False
        self.waiting = False
        for src in (True, False):
            self.media.stop(src)
        self.n.disconnect()
        if self.room:
            self.room.close()
            self.room = None

    def stop_media(self, src):
        self.media.stop(src)
        self.n.command("source" if src else "output", False)

    def update(self):
        if self.closing:
            return None
        now = time.monotonic()
        n = self.n
        if not self.scanning and now > self.scan_due:
            self.scan_due = now + 8
            self.scanning = True
            spawn(self.scan)
        with n.lock:
            if self.connecting and (
                n.epoch or n.error or (not self.waiting and now - self.stamp > 15)
            ):
                self.connecting = False
                if not n.epoch:
                    self.leave()
                    n.error = "Choose one server and check the SSH connection."
            if (
                self.mode == "Client"
                and self.want_connection
                and not n.epoch
                and not self.connecting
            ):
                if now - self.stamp >= 10:
                    self.join()
                else:
                    n.error = "Waiting for server. Retrying automatically. Turn Connection off to stop."
            self.media.check()
            live = bool(n.epoch)
            mix = n.hub == self.name
            play = n.output == self.name
            share = self.name in n.sources
            names = [
                next(k for k, v in menu.items() if v == key)
                for menu, key in zip(self.catalog, self.selected)
            ]
            self.selectors = tuple(
                (tuple(menu), names[i], (i == 0) not in self.media.jobs)
                for i, menu in enumerate(self.catalog)
            )
            self.selectors += (
                (
                    ("Server", "Client"),
                    self.mode,
                    not self.media.jobs and not n.sources and not n.output,
                ),
            )
            actions = (
                True,
                live,
                live and (play or bool(self.selected[1])),
                live and bool(n.hub and n.output),
            )
            if self.media.pending:
                actions = (True, False, False, False)
            desc = (
                ", ".join(n.members) or "Private SSH session",
                "Mixing on " + n.hub if n.hub else "Choose a mixing desktop",
                "Playing on " + n.output if n.output else "Choose an output below",
                ", ".join(n.sources) or "No audio shared",
                "Three-second sample"
                if self.selected[0] == "test"
                else "Local application"
                if self.linux
                else "Mac virtual cable"
                if self.mac
                else "Windows cable",
                "Local playback device",
                "Hosts this session" if self.mode == "Server" else "Joins a server",
            )
            notice = self.media.error or n.error
            if not notice:
                if self.waiting or (live and len(n.members) == 1):
                    notice = "Set the other desktop to " + (
                        "Client." if self.mode == "Server" else "Server."
                    )
                elif self.media.pending:
                    notice = "Opening audio device…"
                elif share:
                    notice = "Sharing audio. Moving the hub or listener stops sharing."
                elif live and not n.hub:
                    notice = (
                        "Turn on Mix here on the desktop that should combine audio."
                    )
                elif live and not n.output:
                    notice = "Select an output and turn on Listen here on the listening desktop."
                elif live:
                    notice = (
                        ""
                        if self.selected[0] == "test"
                        else "Share audio sends the selected source to the hub and listener."
                    )
            detail = f"Hub   /   {n.hub or '—'}      Output   /   {n.output or '—'}\nSources   /   {', '.join(n.sources) or '—'}\n48 kHz stereo   ·   20 ms blocks\nSent {n.tx}   ·   Mixed {n.mixed}   ·   Received {n.rx}   ·   Trimmed {n.trim}\nPlayout gaps {n.starved}   ·   Startup buffer {n.prefill * 20} ms\nRoom role   /   {self.mode}   ·   No mic capture"
            status = (
                ("Connected" if len(n.members) > 1 else "Waiting")
                if live
                else ("Joining" if self.connecting else "Offline")
            )
            self.seen = n.epoch
            self.current = DesktopView(
                self.role,
                status,
                ui.GREEN if len(n.members) > 1 else ui.DIM,
                desc,
                tuple(
                    "ON" if b else "OFF"
                    for b in (
                        live
                        or self.connecting
                        or (self.want_connection and self.mode == "Client"),
                        mix,
                        play,
                        share,
                    )
                ),
                actions,
                names[1],
                tuple(self.catalog[1]),
                True,
                notice,
                detail,
                "",
                "",
                self.expanded,
                self.selectors,
            )
            return self.current

    def choose_at(self, i, name):
        with self.n.lock:
            if i == 2:
                if (
                    name not in ("Server", "Client")
                    or name == self.mode
                    or self.media.jobs
                    or self.n.sources
                    or self.n.output
                ):
                    return
                if self.n.epoch != self.seen:
                    return
                self.mode = name
                self.leave()
                self.n.error = self.media.error = ""
                try:
                    self.settings.write_text(name)
                except OSError:
                    self.media.error = "Role changed for this session only."
                if self.want_connection:
                    self.join()
                return
            if (
                name in self.catalog[i]
                and self.selectors[i][2]
                and self.selectors[i][0] == tuple(self.catalog[i])
            ):
                self.selected[i] = self.catalog[i][name]
                self.media.error = ""

    def toggle(self, i, confirm=None):
        with self.n.lock:
            if not self.current.actions[i] or self.seen != self.n.epoch:
                return
            self.n.error = self.media.error = ""
            on = self.current.values[i] == "OFF"
            if i == 0:
                self.want_connection = on
                if on:
                    self.join()
                else:
                    self.leave()
            elif i == 1:
                self.n.command("hub", on)
            elif on:
                key = self.selected[3 - i]
                if key is not None:
                    self.media.request(i == 3, key)
            else:
                self.stop_media(i == 3)

    def minimize(self):
        with self.n.lock:
            if True in self.media.jobs:
                self.stop_media(True)

    def disconnect(self):
        self.closing = True
        self.n.stopped = True
        self.leave()


def main():
    if sys.platform == "darwin":
        import tkinter as tk
        import panel

        root = tk.Tk()
        root.title("Audio Hub · Preview")
        model = Desktop()

        def dark():
            try:
                return root.tk.call(
                    "tk::unsupported::MacWindowStyle", "isdark", root._w
                ) in ("1", 1)
            except tk.TclError:
                return False

        panel.build(root, model, dark, hub=model)
        try:
            root.mainloop()
        finally:
            model.disconnect()
    elif os.name == "nt":
        import ctypes
        import tkinter as tk
        import panel

        ctypes.windll.user32.SetProcessDPIAware()
        k = ctypes.windll.kernel32
        k.CreateMutexW.restype = ctypes.c_void_p
        mutex = k.CreateMutexW(None, False, r"Local\AudioHubNativePreview")
        if mutex and k.GetLastError() == 183:
            user = ctypes.windll.user32
            user.FindWindowW.restype = ctypes.c_void_p
            hwnd = user.FindWindowW(None, "Audio Hub · Preview")
            if hwnd:
                user.ShowWindow(ctypes.c_void_p(hwnd), 9)
                user.SetForegroundWindow(ctypes.c_void_p(hwnd))
            return
        root = tk.Tk()
        root.title("Audio Hub · Preview")
        model = Desktop()
        panel.build(root, model, hub=model)
        try:
            root.mainloop()
        finally:
            model.disconnect()
    else:
        Panel = runpy.run_path(
            str(HERE / "receiver-panel.py"), run_name="studio_panel"
        )["Panel"]
        from gi.repository import Gtk

        def activate(app):
            wins = app.get_windows()
            win = wins[0] if wins else Panel(app, hub=Desktop())
            win.set_title("Audio Hub · Preview")
            win.show_all()
            win.deiconify()
            win.present()

        app = Gtk.Application(application_id="local.audiohub.Studio")
        app.connect("activate", activate)
        app.run([sys.argv[0]])


if __name__ == "__main__":
    main()
