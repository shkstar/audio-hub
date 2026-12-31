"""One desktop app with the same playback and mic backend. No live audio."""

import os, sys, unittest, tempfile, runpy
from pathlib import Path
from unittest.mock import patch

base = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(base))
from test_presentation import READY, hub_ui
from unified import Unified


class Demo(hub_ui.Controller):
    def begin(self):
        self.events.put(
            (
                "status",
                dict(
                    READY,
                    output="Headphones",
                    devices=["Headphones"],
                    desktop_server="Ubuntu",
                ),
            )
        )


def model(win=True):
    c = Demo()
    u = Unified(c, win)
    u.room.begin = lambda: None
    u.room.scan = lambda: None
    u.room.name = "Windows" if win else "Ubuntu"
    return u


class Checks(unittest.TestCase):
    def test_primary(self):
        u = model()
        u.c.begin()
        v = u.update()
        self.assertEqual(v.values, ("ON", "ON", "OFF"))
        self.assertEqual(
            [x for i, x in enumerate(u.rows) if u.visible(i)],
            ["Connection", "Playback", "Microphone", "Headset", "Listen on"],
        )
        self.assertFalse(u.started)
        u.toggle(2)
        self.assertEqual(u.c.commands.get_nowait(), "mic-on")
        u.room.disconnect()

    def test_advanced(self):
        u = model(False)
        u.c.begin()
        u.update()
        u.change_page()
        self.assertTrue(u.update().advanced)
        u.toggle(2)
        self.assertTrue(u.c.commands.empty())
        u.change_page()
        self.assertFalse(u.update().advanced)
        u.toggle(1)
        self.assertEqual(u.c.commands.get_nowait(), "play-off")
        u.room.disconnect()

    def test_mic_destination_is_independent_of_playback(self):
        for win in (True, False):
            u = model(win)
            self.addCleanup(u.room.disconnect)
            for target in ("Ubuntu", "Windows"):
                for mic in ("ON", "OFF"):
                    u.c.events.put(("status", dict(READY, desktop_server=target, mic=mic)))
                    view = u.update()
                    self.assertEqual(view.subtitles[2], "Ubuntu → Windows 11")
                    self.assertNotIn("Line 1", view.notice + view.subtitles[2])
                    self.assertIn("Line 1 (Virtual Audio Cable)", view.diagnostics)
                    self.assertEqual(view.values[2], mic)

    def test_roles(self):
        for win in (True, False):
            u = model(win)
            u.c.begin()
            u.update()
            self.assertEqual(u.selectors[3], (("Ubuntu", "Windows"), "Ubuntu", True))
            u.choose_at(3, "Ubuntu")
            u.choose_at(3, "Android")
            self.assertTrue(u.c.commands.empty())
            u.choose_at(3, "Windows")
            self.assertEqual(u.c.commands.get_nowait(), "server:Windows")
            u.c.events.put(
                (
                    "server:Windows",
                    dict(READY, desktop_server="Windows", play="OFF", sending=False),
                )
            )
            v = u.update()
            self.assertEqual(u.room.mode, "Server" if win else "Client")
            self.assertEqual(v.values[2], "OFF")
            self.assertEqual(u.selectors[3][1], "Windows")
            self.assertFalse(
                any(
                    word in " ".join((v.role, *v.subtitles)).lower()
                    for word in ("server", "client")
                )
            )
            self.assertFalse(any(u.visible(i) for i in (4, 5, 6, 8, 9)))
            self.assertFalse(u.room.media.jobs)
            self.assertTrue(u.c.commands.empty())
            u.choose_at(3, "Ubuntu")
            self.assertEqual(u.c.commands.get_nowait(), "server:Ubuntu")
            u.room.disconnect()


def gui(dest):
    if os.name == "nt":
        import ctypes, panel, tkinter as tk
        from PIL import ImageGrab

        ctypes.windll.user32.SetProcessDPIAware()
        with tempfile.TemporaryDirectory() as tmp:
            panel.rootdir = Path(tmp)
            root = tk.Tk()
            u = model()
            panel.build(root, u.c, lambda: False, hub=u)

            def capture():
                ImageGrab.grab(window=root.winfo_id()).save(dest)
                u.change_page()
                root.after(600, back)

            def back():
                assert u.advanced
                assert root.winfo_height() >= root.winfo_children()[0].winfo_reqheight()
                u.change_page()
                root.after(400, root.destroy)

            root.after(500, capture)
            root.mainloop()
    else:
        panel = runpy.run_path(str(base / "receiver-panel.py"), run_name="test_ui")
        from gi.repository import Gtk, Gdk, GLib

        app = Gtk.Application()
        app.register(None)
        frame = panel["Panel"](app, hub=model(False))
        frame.show_all()

        def capture():
            w, h = frame.get_size()
            Gdk.pixbuf_get_from_window(frame.get_window(), 0, 0, w, h).savev(
                dest, "png", [], []
            )
            assert sum(r.get_visible() for _, r in frame.parts) == 5
            frame.change_page()
            assert sum(r.get_visible() for _, r in frame.parts) == 6
            frame.change_page()
            assert sum(r.get_visible() for _, r in frame.parts) == 5
            frame.destroy()
            Gtk.main_quit()
            return False

        GLib.timeout_add(500, capture)
        Gtk.main()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        gui(sys.argv[1])
    else:
        unittest.main()
