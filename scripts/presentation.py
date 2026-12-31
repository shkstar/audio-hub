"""Shared panel layout, command validation and artwork for both desktops."""

from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
import time

from PIL import Image, ImageDraw

BG = "#f5f6f8"
CARD = "#ffffff"
INK = "#192333"
DIM = "#556478"
BLUE = "#205fc9"
GREEN = "#097353"
WARM = "#ad4325"
BORDER = "#e0e5ec"
HOVER = "#e7eefb"
DARK = {
    BG: "#16191f",
    CARD: "#222731",
    INK: "#f0f4fc",
    DIM: "#bdc8da",
    BLUE: "#89b9ff",
    GREEN: "#6de3b8",
    WARM: "#ffab87",
    BORDER: "#37404e",
    HOVER: "#2b3d58",
    "#909bac": "#68778e",
}


def tint(color, dark):
    return DARK.get(color, color) if dark else color


def windows_dark():
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


def desktop_dark(scheme, theme, prefer):
    if scheme in ("prefer-dark", "prefer-light"):
        return scheme == "prefer-dark"
    return prefer or "dark" in (theme or "").lower()


ROWS = ("Connection", "Playback", "Microphone", "Headset")
ICONS = ("link", "speaker", "mic", "headset")
TITLE = "Audio Hub"
EXIT = "Disconnect and exit"
# The headset return is independent of the playback destination.
MIC_ROUTE = "Ubuntu → Windows 11"
HINT = "Closing the window minimizes it and releases the mic opened here."
WIDTH = 444
PADDING = 20
ROW_HEIGHT = 72
TICK_MS = 220


@lru_cache(maxsize=64)
def artwork(name, color=BLUE, scale=1.0):
    """Render a small shared set of antialiased icons in memory."""
    w, h = (
        (44, 26)
        if name.startswith("switch")
        else ((40, 40) if name == "logo" else (24, 24))
    )
    k = 8
    img = Image.new("RGBA", (w * k, h * k))
    d = ImageDraw.Draw(img)

    def rect(points, r, fill):
        d.rounded_rectangle(
            tuple(round(i * k) for i in points), round(r * k), fill=fill
        )

    def line(*points):
        p = [(round(x * k), round(y * k)) for x, y in points]
        d.line(p, fill=color, width=2 * k, joint="curve")
        for x, y in (p[0], p[-1]):
            d.ellipse((x - k, y - k, x + k, y + k), fill=color)

    def arc(x, y, r, start, end):
        d.arc(
            ((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k),
            start,
            end,
            fill=color,
            width=2 * k,
        )

    if name == "logo":
        rect((0, 0, 40, 40), 12, BLUE)
        for x, v in enumerate((4, 9, 13, 7, 4)):
            rect((6.5 + x * 6, 20 - v, 9.5 + x * 6, 20 + v), 1.5, CARD)
    elif name.startswith("switch"):
        rect((0, 0, 44, 26), 13, color)
        x = 21 if name == "switch-on" else 3
        rect((x, 3, x + 20, 23), 10, CARD)
    elif name == "mix":
        for x, y in [(5, 8), (12, 16), (19, 10)]:
            line((x, 4), (x, 20))
            rect((x - 3, y - 2, x + 3, y + 2), 2, color)
    elif name == "share":
        line((4, 14), (4, 20), (20, 20), (20, 14))
        line((12, 15), (12, 3))
        line((6, 9), (12, 3), (18, 9))
    elif name == "audio":
        for x, half in [(4, 3), (8, 7), (12, 5), (16, 9), (20, 3)]:
            line((x, 12 - half), (x, 12 + half))
    elif name == "computer":
        rect((2, 4, 22, 17), 3, color)
        rect((4, 6, 20, 15), 1, CARD)
        line((12, 17), (12, 20))
        line((8, 20), (16, 20))
    elif name == "link":
        arc(7, 12, 5, 90, 270)
        arc(17, 12, 5, -90, 90)
        for y in (8, 16):
            line((7, y), (9, y))
            line((15, y), (17, y))
        line((8, 12), (16, 12))
    elif name == "speaker":
        line((3, 9), (7, 9), (12, 5), (12, 19), (7, 15), (3, 15), (3, 9))
        arc(12, 12, 6, -45, 45)
        arc(12, 12, 10, -45, 45)
    elif name == "mic":
        rect((8, 2, 16, 15), 4, color)
        rect((10, 4, 14, 13), 2, CARD)
        arc(12, 11, 8, 0, 180)
        line((12, 18), (12, 21))
        line((9, 21), (15, 21))
    elif name == "headset":
        arc(12, 13, 10, 180, 360)
        for x in (2, 16):
            rect((x, 12, x + 6, 21), 2, color)
            rect((x + 2, 14, x + 4, 19), 1, CARD)
    else:
        raise ValueError(name)
    stream = BytesIO()
    img.resize((round(w * scale), round(h * scale)), Image.Resampling.LANCZOS).save(
        stream, "PNG"
    )
    return stream.getvalue()


@dataclass(frozen=True)
class View:
    role: str
    status: str
    tone: str
    subtitles: tuple
    values: tuple
    actions: tuple
    choice: str
    choices: tuple
    selectable: bool
    notice: str
    diagnostics: str
    network: str
    message: str
    expanded: bool

    def switch(self, i):
        on = self.values[i] == "ON"
        label = self.values[i].capitalize()
        if i == 2 and on:
            label = "Live"
        color = (WARM if i == 2 else BLUE) if on else "#909bac"
        if self.values[i] not in ("ON", "OFF", "CHECKING"):
            color = WARM
        return label, color, "switch-on" if on else "switch-off"

    @property
    def disclosure(self):
        return "▴  Hide details" if self.expanded else "▾  Details"


class Presenter:
    def __init__(self, controller, windows):
        self.c = controller
        self.windows = windows
        self.role = "Windows client" if windows else "Linux receiver"
        self.deadline = None
        self.expanded = False
        self.problem = ""
        self.current = None
        self.generation = 0

    def update(self):
        v, a, net, note, w, dev = self.c.view()
        d = self.c.last or {}
        fresh = v[0] != "CHECKING"
        connected = v[0] == "ON"
        status = (
            "Connected"
            if connected
            else (
                "Offline"
                if v[0] == "OFF"
                else ("Connecting" if v[0] == "WAITING" else "Checking")
            )
        )
        tone = GREEN if connected else (DIM if status == "Offline" else WARM)
        output = d.get("output", "Unavailable") if fresh else "Checking devices"
        path = net.split("  ", 1)[0] if connected else net
        mac = getattr(self.c, "mac", None)
        target_mac = (
            d.get("mic_target") == "Mac"
            if d.get("mic_remembered") or v[2] == "ON"
            else bool(mac and mac.owner)
        )
        direction = "Ubuntu → Mac" if target_mac else MIC_ROUTE
        detail = self.c.details() + (
            "\nMic input on Mac  ·  BlackHole 16ch"
            if target_mac
            else "\nMic input on Windows 11  ·  Line 1 (Virtual Audio Cable)"
        )
        if connected:
            detail = net + "\n" + detail
        notice = note if not note.startswith("Output: ") else ""
        if self.deadline is not None:
            if self.c.finished():
                self.c.close()
                return None
            if time.monotonic() >= self.deadline:
                self.deadline = None
                self.problem = "Shutdown unconfirmed. Check the connection and retry."
            else:
                a = [None] * 3
                status = "Stopping"
                tone = WARM
                notice = "Disconnecting both desktops…"
        if self.problem:
            notice = self.problem
        if not notice and v[2] in ("OTHER", "PARTIAL", "LINKED"):
            notice = "Check microphone routing before sharing audio."
        if not notice and v[2] == "ON":
            notice = (
                "Mic live. It will resume on reconnect. Turn it off to forget."
                if d.get("mic_remembered")
                else "Microphone live. Changing headsets turns it off."
            )
        if not notice and fresh and v[2] == "OFF" and d.get("mic_remembered"):
            notice = (
                "Mic off. It will resume on the next connection."
                if connected
                else "Mic saved for reconnect. Click Saved to cancel."
            )
        if not notice and output == "Unavailable":
            notice = "No matching headset. Check the device or choose Auto."
        if not notice and v[1] == "SYNCING":
            notice = "Waiting for Windows to confirm playback."
        if not notice and self.c.busy:
            notice = "Applying changes…"
        if (
            fresh
            and (not connected or target_mac or (mac and mac.owner))
            and v[2] == "OFF"
            and d.get("mic_remembered")
        ):
            notice = "Mic saved for reconnect. Click Saved to cancel."
            v[2] = "SAVED"
            if a[0]:
                a[2] = "mic-off"
        options = tuple(dict.fromkeys(["Auto", *dev, w]))
        if self.current and (
            self.current.network != net
            or self.current.subtitles[3] != output
            or self.current.actions[2] != a[2]
            or self.current.choice != w
        ):
            self.generation += 1
        self.current = View(
            self.role,
            status,
            tone,
            (path, "Windows 11 → Ubuntu", direction, output),
            tuple(v),
            tuple(a),
            w,
            options,
            bool(a[0] and v[2] in ("ON", "OFF", "PARTIAL") and (dev or w != "Auto")),
            notice,
            detail
            + "\n\n"
            + (
                "Close to the system tray. Click the icon to reopen or right-click for Exit. Closing releases the mic opened here."
                if self.windows
                else HINT
            ),
            net,
            note,
            self.expanded,
        )
        return self.current

    def toggle(self, index):
        before = self.current
        action = before.actions[index]
        if not action:
            return
        if action == "mic-on":
            generation = self.generation
            after = self.update()
            if (
                not after
                or after.actions[index] != action
                or generation != self.generation
                or before.subtitles[2:] != after.subtitles[2:]
                or before.choice != after.choice
                or before.network != after.network
            ):
                return
        self.problem = ""
        self.c.send(action)

    def choose(self, value):
        v = self.current
        if v.selectable and value in v.choices and value != v.choice:
            self.problem = ""
            self.c.send("select:" + value)

    def minimize(self):
        self.generation += 1
        self.c.commands.put("release")

    def disconnect(self):
        if self.current.actions[0] and self.c.send("disconnect"):
            self.problem = ""
            self.deadline = time.monotonic() + 18
