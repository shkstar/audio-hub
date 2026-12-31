"""Real Tk/Explorer integration with a simulated audio controller only."""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

if os.name == "nt":
    import tkinter as tk
    from test_unified import model
    import panel
    import win_tray as tray


@unittest.skipUnless(os.name == "nt", "Windows only")
class TrayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data = patch.object(panel, "rootdir", Path(tmp.name))
        data.start()
        self.addCleanup(data.stop)
        self.root = tk.Tk()
        self.root.title("Audio Hub test")
        self.addCleanup(self.cleanup)
        self.name = "AudioHubTest" + uuid4().hex
        self.model = model()
        self.model.c.finished = lambda: False
        panel.build(
            self.root,
            self.model.c,
            lambda: False,
            hub=self.model,
            notification=lambda r, fn: tray.Tray(r, fn, self.name),
        )
        self.icon = self.root.tray
        self.root.update()
        self.assertTrue(self.icon.added)
        self.assertEqual(tray.find(self.name, None), self.icon.hwnd)

    def cleanup(self):
        if not self.icon.closed:
            self.root.destroy()
        self.model.room.disconnect()

    def wait(self, condition):
        end = time.monotonic() + 3
        while not condition():
            self.assertLess(time.monotonic(), end)
            self.root.update()
            time.sleep(0.015)

    def hide(self):
        win = self.root.winfo_id()
        parent = tray.api(tray.user, "GetParent", tray.PTR, tray.PTR)(win)
        tray.post(parent, 0x10, 0, 0)
        self.wait(lambda: self.root.state() == "withdrawn")
        self.assertFalse(tray.user.IsWindowVisible(parent))
        self.assertEqual(self.model.c.commands.get_nowait(), "release")
        self.assertTrue(self.model.c.commands.empty())

    def check_exit(self):
        self.wait(lambda: self.model.primary.deadline is not None)
        self.assertEqual(self.model.c.commands.get_nowait(), "disconnect")
        self.model.c.finished = lambda: True
        self.wait(lambda: self.icon.closed)
        self.assertFalse(tray.find(self.name, None))
        self.assertFalse(tray.notify(1, tray.c.byref(self.icon.data)))

    def test_tray(self):
        self.hide()
        tray.post(self.icon.hwnd, tray.MESSAGE, 1, 0x202)
        self.wait(lambda: self.root.state() == "normal")
        self.hide()
        self.assertTrue(tray.restore_existing(self.name))
        self.wait(lambda: self.root.state() == "normal")
        self.hide()
        tray.notify(2, tray.c.byref(self.icon.data))
        tray.post(self.icon.hwnd, tray.taskbar_created, 0, 0)
        self.wait(lambda: tray.notify(1, tray.c.byref(self.icon.data)))
        # Exercise the actual right-click handler and native menu creation
        # without sending system-wide mouse or keyboard events.
        with patch.object(tray, "menu_track", return_value=tray.EXIT) as choose:
            tray.post(self.icon.hwnd, tray.MESSAGE, 1, 0x205)
            self.check_exit()
            choose.assert_called_once()

    def test_button(self):
        def buttons(root):
            for w in root.winfo_children():
                if isinstance(w, tk.Button):
                    yield w
                yield from buttons(w)

        next(
            b for b in buttons(self.root) if b["text"] == "Disconnect and exit"
        ).invoke()
        self.check_exit()

    def test_no_tray(self):
        with patch.object(self.icon, "ensure", return_value=False):
            self.icon.hide()
            self.assertEqual(self.root.state(), "iconic")


if __name__ == "__main__":
    unittest.main()
