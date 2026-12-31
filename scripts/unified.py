"""One desktop app. Everyday audio and optional multi-device mixing share a window."""

from dataclasses import dataclass, replace
from time import monotonic
import presentation as ui
from studio import Desktop


@dataclass(frozen=True)
class Screen:
    primary: ui.View
    room: ui.View
    advanced: bool
    menus: tuple

    def __getattr__(self, key):
        return getattr(self.room if self.advanced else self.primary, key)

    @property
    def actions(self):
        return self.primary.actions + self.room.actions

    @property
    def subtitles(self):
        return (
            self.primary.subtitles[:3]
            + self.room.subtitles[:4]
            + self.primary.subtitles[3:4]
            + self.room.subtitles[4:6]
            + (
                "Switching stops mic"
                if self.primary.values[2] == "ON"
                else "Playback destination",
            )
            + (("Ubuntu headset mic",) if len(self.menus) > 4 else ())
        )

    def switch(self, i):
        return self.primary.switch(i) if i < 3 else self.room.switch(i - 3)


class Unified:
    rows = ui.ROWS[:3] + (
        "Room connection",
        "Mix here",
        "Listen here",
        "Send to room",
        "Headset",
        "Audio source",
        "Local output",
        "Listen on",
    )
    icons = (
        ui.ICONS[:3]
        + Desktop.icons[:4]
        + ui.ICONS[3:]
        + Desktop.icons[4:6]
        + ("computer",)
    )
    switches = 7
    advanced = False
    started = False
    expanded = False

    def __init__(self, controller, windows):
        self.c = controller
        self.mac = getattr(controller, "mac", None)
        if self.mac:
            self.rows += ("Send mic to",)
            self.icons += ("mic",)
        self.primary = ui.Presenter(controller, windows)
        self.room = Desktop()
        self.room.scan_due = float("inf")
        self.windows = windows
        self.server = None
        self.role = self.room.name
        self.next_mix = 0
        self.auto_mix = True
        self.tip = ""
        self.send_key = None

    def visible(self, i):
        return (i not in (0, 1, 2, 7, 10)) == self.advanced

    def change_page(self):
        if self.primary.deadline is not None or (not self.server and not self.mac):
            return
        self.advanced = not self.advanced
        self.expanded = False
        if self.advanced and not self.started:
            self.start_room()

    def start_room(self):
        self.started = True
        self.room.scan_due = 0
        self.room.begin()

    def sync_server(self, v):
        d = self.c.last or {}
        if v.values[0] == "CHECKING":
            return
        server = d.get("desktop_server", "Ubuntu")
        changed = self.server != server
        if changed:
            if self.started:
                self.room.leave()
            self.server = server
            self.room.mode = "Server" if self.room.name == server else "Client"
            self.room.want_connection = False
            self.started = False
            self.tip = ""
            self.next_mix = 0
            self.auto_mix = True
        if not d.get("enabled") and self.started and not self.advanced:
            self.room.leave()
            self.room.want_connection = False
            self.started = False
        if (
            not self.started
            and not self.primary.deadline
            and (
                self.advanced
                or (not self.mac and server == "Windows" and d.get("enabled"))
            )
        ):
            self.start_room()
        n = self.room.n
        if (
            self.auto_mix
            and self.room.mode == "Server"
            and n.epoch
            and not n.hub
            and len(n.members) > 1
            and monotonic() > self.next_mix
        ):
            self.next_mix = monotonic() + 2
            n.command("hub", True)

    def reverse_play(self):
        n = self.room.n
        if self.windows:
            if n.output == n.name:
                self.room.stop_media(False)
            elif self.room.selected[1]:
                self.room.media.request(False, self.room.selected[1])
            else:
                self.tip = "Choose your Windows output first."
        elif n.name in n.sources:
            self.room.stop_media(True)
        elif not n.output:
            self.tip = "Choose a Windows output and turn on Playback there first."
        else:
            apps = [v for v in self.room.catalog[0].values() if v != "test"]
            key = self.room.selected[0]
            if key == "test" and len(apps) == 1:
                key = apps[0]
            if key == "test" or key not in apps or key != self.send_key:
                self.tip = "Start an Ubuntu app. If several are playing, choose one in Advanced."
                return
            self.room.media.request(True, key)

    def reverse_view(self, v, r):
        n = self.room.n
        on = n.output == n.name if self.windows else n.name in n.sources
        ready = bool(n.hub and len(n.members) > 1 and not self.room.media.pending)
        state = "ON" if on and n.sources else "READY" if on else "OFF"
        sub = "Receive Ubuntu audio" if self.windows else "Send app to Windows"
        if not self.windows:
            apps = [(k, v) for k, v in self.room.catalog[0].items() if v != "test"]
            selected = self.room.selected[0]
            current = next(
                ((label, key) for label, key in apps if key == selected),
                apps[0] if len(apps) == 1 else ("Choose app in Advanced", None),
            )
            sub, self.send_key = current
        if not ready and not on:
            sub = "Waiting for both desktops"
        note = self.tip or self.room.media.error or v.notice
        if self.windows and not self.room.selected[1]:
            note = "Choose a headset on Windows, then turn on Playback."
        elif self.windows and on and not n.sources:
            note = "Ready. Turn on Playback on Ubuntu to send the app audio."
        elif not self.windows and ready and not n.output:
            note = "Choose a headset and turn on Playback on Windows first."
        if v.values[2] == "ON":
            note = v.notice or f"Microphone live  ·  {v.subtitles[2]}"
        return replace(
            v,
            values=(v.values[0], state, v.values[2]),
            actions=(
                v.actions[0],
                "reverse" if (ready or on) and v.actions[0] else None,
                v.actions[2],
            ),
            subtitles=(
                v.subtitles[0],
                sub,
                v.subtitles[2],
                r.menus[1][1] if self.windows else v.subtitles[3],
            ),
            notice=note,
        )

    def update(self):
        self.primary.expanded = self.expanded and not self.advanced
        self.room.expanded = self.expanded and self.advanced
        v = self.primary.update()
        if v is None:
            self.room.disconnect()
            return None
        self.sync_server(v)
        r = self.room.update()
        first = (v.choices, v.choice, v.selectable)
        if self.server == "Windows" and self.mac:
            v = replace(
                v,
                values=(v.values[0], "REMOTE", v.values[2]),
                subtitles=(v.subtitles[0], "Use Ubuntu or Windows", *v.subtitles[2:]),
                actions=(v.actions[0], None, v.actions[2]),
            )
        elif self.server == "Windows":
            v = self.reverse_view(v, r)
            if self.windows:
                first = self.room.selectors[1]
        can_flip = bool(
            (self.c.last or {}).get("desktop_server")
            and v.actions[0]
            and not self.room.media.pending
        )
        self.selectors = (
            (first,)
            + self.room.selectors[:2]
            + ((("Ubuntu", "Windows"), self.server or "Ubuntu", can_flip),)
        )
        if self.mac:
            can_choose = bool(
                v.actions[0]
                and v.values[2] == "OFF"
                and not (self.c.last or {}).get("mic_remembered")
                and not (self.mac.thread and self.mac.thread.is_alive())
            )
            self.selectors += (
                (
                    ("Windows 11", "This Mac"),
                    "This Mac" if self.mac.owner else "Windows 11",
                    can_choose,
                ),
            )
        if (
            self.server == "Windows"
            and self.room.n.output
            and self.room.n.output != "Windows"
        ):
            v = replace(v, notice=f"Advanced audio is playing on {self.room.n.output}.")
        if self.server == "Ubuntu" and (r.values[3] == "ON" or r.values[2] == "ON"):
            state = (
                "Sending audio to room" if r.values[3] == "ON" else "Listening to room"
            )
            v = replace(v, notice=" · ".join(filter(None, (v.notice, state))))
        mic = v.values[2]
        context = f"Playback {v.values[1]} · Mic {mic} · {v.subtitles[2]}"
        r = replace(
            r,
            role=self.room.name + "  ·  Multi-device",
            notice=context + ("\n" + r.notice if r.notice else ""),
        )
        v = replace(v, role=self.role)
        self.screen = Screen(v, r, self.advanced, self.selectors)
        return self.screen

    def toggle(self, index):
        if not self.visible(index) or not self.screen.actions[index]:
            return
        self.tip = ""
        if index == 1 and self.server == "Windows":
            if self.c.busy or self.c.pending or monotonic() - self.c.seen > 6:
                return
            self.reverse_play()
        elif index < 3:
            if index == 0 and self.primary.current.actions[0] == "disconnect":
                self.room.leave()
                self.room.want_connection = False
                self.started = False
            self.primary.toggle(index)
        else:
            if index == 4:
                self.auto_mix = False
            self.room.toggle(index - 3)

    def choose_at(self, index, value):
        if not self.visible(index + 7):
            return
        self.tip = ""
        if index == 4 and self.mac:
            choices, current, enabled = self.selectors[4]
            if enabled and value in choices and value != current and not self.c.busy:
                try:
                    self.mac.choose(value == "This Mac")
                except OSError:
                    self.mac.error = "Unable to save the microphone destination."
        elif index == 3:
            if (
                value in ("Ubuntu", "Windows")
                and value != self.server
                and self.selectors[3][2]
            ):
                self.room.minimize()
                self.c.send("server:" + value)
        elif index == 0 and self.server == "Windows" and self.windows:
            self.room.choose_at(1, value)
        elif index == 0:
            self.primary.choose(value)
        else:
            self.room.choose_at(index - 1, value)

    def minimize(self):
        if self.mac:
            self.mac.stop()
        self.primary.minimize()
        self.room.minimize()

    def disconnect(self):
        self.room.want_connection = False
        self.room.leave()
        self.started = False
        self.advanced = False
        self.primary.disconnect()
