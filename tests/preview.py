"""Render synthetic fixtures into an isolated panel. Never open a control channel."""

import os, runpy, sys, tempfile
from pathlib import Path
from test_presentation import READY, hub_ui


from unified import Unified


class Preview(hub_ui.Controller):
    def begin(self):
        self.events.put(
            (
                "status",
                dict(
                    READY,
                    output="Studio headset",
                    devices=["Studio headset"],
                    desktop_server="Ubuntu",
                    health="12,400 packets   /   0 missing   /   0 recovered\n0 empty observations   /   0 trims",
                ),
            )
        )


def linux(dest):
    module = runpy.run_path(
        str(Path(__file__).resolve().parents[1] / "scripts" / "receiver-panel.py"),
        run_name="preview_ui",
    )
    from gi.repository import Gtk, Gdk, GLib

    app = Gtk.Application()
    app.register(None)
    mode = [False]
    ctrl = Preview()
    frame = module["Panel"](app, ctrl, lambda: mode[0], hub=Unified(ctrl, False))
    frame.set_decorated(False)
    frame.show_all()

    def render():
        w, h = frame.get_size()
        shot = Gdk.pixbuf_get_from_window(frame.get_window(), 0, 0, w, h)
        assert frame.dark == mode[0]
        shot.savev(
            str(dest.with_stem(dest.stem + "-dark") if mode[0] else dest), "png", [], []
        )
        if not mode[0]:
            mode[0] = True
            GLib.timeout_add(550, render)
            return False
        frame.disclose()
        GLib.timeout_add(200, finish)
        return False

    def finish():
        assert frame.details.get_visible()
        frame.disclose()
        assert not frame.details.get_visible()
        frame.destroy()
        Gtk.main_quit()
        return False

    GLib.timeout_add(300, render)
    Gtk.main()


def windows(dest):
    import panel, tkinter as tk, ctypes
    from PIL import ImageGrab

    ctypes.windll.user32.SetProcessDPIAware()
    with tempfile.TemporaryDirectory() as work:
        panel.rootdir = Path(work)
        root = tk.Tk()
        root.title("Audio Hub preview")
        mode = [False]
        ctrl = Preview()
        model = panel.build(root, ctrl, lambda: mode[0], hub=Unified(ctrl, True))

        def render():
            shot = ImageGrab.grab(window=root.winfo_id())
            shot.save(dest.with_stem(dest.stem + "-dark") if mode[0] else dest)
            if not mode[0]:
                mode[0] = True
                root.after(1400, render)
                return
            model.expanded = True
            root.after(400, root.destroy)

        root.after(350, render)
        root.mainloop()


if __name__ == "__main__":
    (windows if os.name == "nt" else linux)(Path(sys.argv[1]))
