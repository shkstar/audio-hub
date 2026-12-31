import ctypes
import json
import os
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

if os.name == "nt":
    import client
import presentation as ui
from hub_ui import Controller, exchange, open_control

rootdir = Path(__file__).resolve().parent


def cli(cmd):
    p = open_control()
    try:
        d = exchange(p, "status")
        if cmd == "--stop":
            d = exchange(p, "disconnect")
            if not d.get("enabled", True):
                for _ in range(10):
                    if not client.managed():
                        break
                    time.sleep(0.5)
                if client.managed():
                    client.stop()
        if cmd == "--play-on":
            if not d.get("enabled"):
                d = exchange(p, "connect")
            for _ in range(24):
                if d.get("live") and client.managed():
                    if d["play"] != "ON":
                        d = exchange(p, "play-on")
                    break
                if d.get("state") == "waiting" and not client.managed():
                    client.ensure()
                time.sleep(1)
                d = exchange(p, "status")
        d["return_verified"] = client.managed() and client.returning()
        print(json.dumps(d))
        return int(
            bool(d.get("error")) or (cmd == "--play-on" and d.get("play") != "ON")
        )
    finally:
        p.kill()
        p.wait()


def main():
    import win_tray

    win_tray.identify()
    win = ctypes.windll.user32
    win.SetProcessDPIAware()
    win.FindWindowW.restype = ctypes.c_void_p
    win.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    win.SetForegroundWindow.argtypes = [ctypes.c_void_p]
    k = ctypes.windll.kernel32
    k.CreateMutexW.restype = ctypes.c_void_p
    title = ui.TITLE
    for _ in range(30):
        mutex = k.CreateMutexW(None, False, "Local\\AudioHubPanelV1")
        if k.GetLastError() != 183:
            break
        k.CloseHandle(ctypes.c_void_p(mutex))
        if win_tray.restore_existing():
            return
        hwnd = win.FindWindowW(None, title)
        if hwnd:
            win.ShowWindow(hwnd, 9)
            win.SetForegroundWindow(hwnd)
            return
        time.sleep(0.1)
    else:
        return
    root = tk.Tk()
    root.title(title)
    from unified import Unified

    controller = Controller()
    build(root, controller, hub=Unified(controller, True), notification=win_tray.Tray)
    try:
        root.mainloop()
    finally:
        if root.tray:
            root.tray.close()
        k.CloseHandle(ctypes.c_void_p(mutex))


def build(
    root, controller, dark_preference=ui.windows_dark, hub=None, notification=None
):
    model = hub or ui.Presenter(controller, True)
    rows, icons_used = (hub.rows, hub.icons) if hub else (ui.ROWS, ui.ICONS)
    unified = hasattr(model, "change_page")
    switches = model.switches if unified else (4 if hub else 3)
    parts = []
    picks = []
    root.configure(bg=ui.BG)
    scale = max(1, round(root.winfo_fpixels("1i") / 96, 2))

    def px(n):
        return round(scale * n)

    def font(n, bold=False):
        return (
            "Helvetica Neue" if sys.platform == "darwin" else "Segoe UI",
            -px(n),
            "bold" if bold else "normal",
        )

    images = {}

    def picture(name, color=ui.BLUE):
        if (name, color) not in images:
            images[name, color] = tk.PhotoImage(
                master=root, data=ui.artwork(name, color, scale)
            )
        return images[name, color]

    def label(parent, text, size, fg=ui.INK, bold=False, **kw):
        return tk.Label(
            parent,
            bg=parent["bg"],
            fg=fg,
            text=text,
            font=font(size, bold),
            anchor="w",
            justify="left",
            padx=0,
            pady=0,
            **kw,
        )

    def fit(widget, value, max_width):
        import tkinter.font as fonts

        f = fonts.Font(root=root, font=widget["font"])
        if f.measure(value) > max_width:
            while value and f.measure(value + "…") > max_width:
                value = value[:-1]
            value += "…"
        widget.configure(text=value)

    def flat(parent, cmd, **kw):
        return tk.Button(
            parent,
            bg=parent["bg"],
            activebackground="#e7eefb",
            activeforeground=ui.BLUE,
            bd=0,
            relief="flat",
            cursor="hand2",
            takefocus=True,
            command=cmd,
            **kw,
        )

    root.iconphoto(True, picture("logo"))
    root.minsize(px(ui.WIDTH), px(415))
    root.resizable(True, True)

    def fit_window():
        if root.state() != "normal":
            return
        height = max(px(415), box.winfo_reqheight())
        root.minsize(px(ui.WIDTH), height)
        if root.winfo_height() < height or root.winfo_height() == getattr(
            fit_window, "previous", 0
        ):
            root.geometry(f"{max(px(ui.WIDTH), root.winfo_width())}x{height}")
        fit_window.previous = height

    def schedule_fit():
        # Tk can report the previous page's height until nested rows finish packing.
        root.after_idle(fit_window)
        root.after(60, fit_window)

    def restored(event):
        if event.widget == root:
            schedule_fit()

    root.bind("<Map>", restored)
    box = tk.Frame(root, bg=ui.BG, padx=px(ui.PADDING), pady=px(16))
    box.pack(fill="both", expand=True)
    top = tk.Frame(box, bg=ui.BG)
    top.pack(fill="x", pady=(0, px(16)))
    label(top, "", 1, image=picture("logo")).pack(side="left", padx=(0, px(12)))
    status = label(top, "", 13, bold=True)
    status.pack(side="right")
    label(top, ui.TITLE, 20, bold=True).pack(fill="x")
    subtitle = label(top, model.role, 13, ui.DIM)
    subtitle.pack(fill="x")
    group = tk.Frame(
        box, bg=ui.CARD, highlightthickness=1, highlightbackground=ui.BORDER
    )
    group.pack(fill="x")
    buttons = []
    sub = []
    icons = []

    def toggle(i):
        model.toggle(i)
        refresh()

    for i, name in enumerate(rows):
        divider = tk.Frame(group, bg=ui.BORDER, height=1)
        if i and not unified:
            divider.pack(fill="x", padx=px(15))
        row = tk.Frame(
            group,
            bg=ui.CARD,
            height=px(ui.ROW_HEIGHT),
            width=px(ui.WIDTH - 2 * ui.PADDING - 2),
        )
        parts.append((divider, row))
        if not unified:
            row.pack(fill="x")
        row.pack_propagate(False)
        icon = label(row, "", 1, image=picture(icons_used[i], ui.DIM))
        icon.pack(side="left", padx=(px(16), px(13)))
        icons.append(icon)
        if i < switches:
            switch = flat(
                row,
                lambda i=i: toggle(i),
                font=font(13, True),
                compound="right",
                padx=px(3),
                pady=px(6),
            )
            switch.pack(side="right", padx=(0, px(13)))
            buttons.append(switch)
        else:
            pick = ttk.Combobox(row, state="readonly", width=12, font=font(14))
            pick.pack(side="right", padx=(px(6), px(16)), ipady=px(3))
            picks.append(pick)
            pick.bind(
                "<<ComboboxSelected>>",
                lambda e, j=i - switches: (
                    hub.choose_at(j, e.widget.get())
                    if hub
                    else model.choose(e.widget.get())
                ),
            )
        texts = tk.Frame(row, bg=ui.CARD)
        texts.pack(side="left", fill="x", expand=True)
        label(texts, name, 15, bold=True).pack(fill="x")
        small = label(texts, "", 13, ui.DIM)
        small.pack(fill="x", pady=(px(2), 0))
        sub.append(small)
    notice = label(box, "", 13, ui.WARM, wraplength=px(398))
    footer = tk.Frame(box, bg=ui.BG)
    footer.pack(fill="x", pady=(px(13), 0))

    def details():
        model.expanded = not model.expanded
        refresh()

    expand = flat(footer, details, font=font(14, True), fg=ui.BLUE)
    expand.pack(side="left")
    if unified:

        def change():
            model.change_page()
            refresh()

        more = flat(footer, change, text="Advanced", font=font(13, True), fg=ui.BLUE)
        more.pack(side="left", padx=px(8))

    # Both exit paths ask the existing controller to stop its managed session.
    # An in-flight poll can briefly disable the controls. Retry without silently
    # discarding a tray click, and surface any unconfirmed stop in the panel.
    exit_pending = False

    def request_exit():
        nonlocal exit_pending
        if not unified or not notification:
            model.disconnect()
            return
        if exit_pending or model.primary.deadline is not None:
            return
        exit_pending = True
        until = time.monotonic() + 7

        def try_stop():
            nonlocal exit_pending
            if model.primary.deadline is not None:
                exit_pending = False
                return
            if model.primary.current and model.primary.current.actions[0]:
                model.disconnect()
                if model.primary.deadline is not None:
                    exit_pending = False
                    return
            if time.monotonic() < until:
                root.after(250, try_stop)
                return
            exit_pending = False
            model.primary.problem = (
                "Cannot confirm disconnect. Check the connection and retry."
            )
            if root.tray:
                root.tray.show()

        try_stop()

    quitbtn = flat(
        footer,
        request_exit,
        text=ui.EXIT,
        font=font(13),
        fg=ui.DIM,
        padx=px(4),
        pady=px(5),
    )
    quitbtn.pack(side="right")
    diagnostic = label(box, "", 13, ui.DIM, wraplength=px(395))
    # Retain original tokens to recolor existing widgets without closing dialogs,
    # resetting the headset selection or restarting the audio session.
    colors = []

    def collect(widget):
        for prop in (
            "bg",
            "fg",
            "activebackground",
            "activeforeground",
            "disabledforeground",
            "highlightbackground",
        ):
            if prop in widget.keys() and str(widget[prop]) in ui.DARK:
                colors.append((widget, prop, str(widget[prop])))
        for child in widget.winfo_children():
            collect(child)

    collect(root)
    style = ttk.Style(root)
    style.theme_use("clam")

    def paint(dark):
        for widget, prop, value in colors:
            widget.configure(**{prop: ui.tint(value, dark)})
        for i in range(switches, len(rows)):
            icons[i].config(image=picture(icons_used[i], ui.tint(ui.DIM, dark)))
        bg = ui.tint(ui.BG, dark)
        ink = ui.tint(ui.INK, dark)
        line = ui.tint(ui.BORDER, dark)
        style.configure(
            "TCombobox",
            fieldbackground=bg,
            background=bg,
            foreground=ink,
            arrowcolor=ink,
            bordercolor=line,
            lightcolor=line,
            darkcolor=line,
            padding=3,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", bg)],
            background=[("active", ui.tint(ui.HOVER, dark))],
            foreground=[("disabled", ui.tint(ui.DIM, dark)), ("readonly", ink)],
            selectbackground=[("readonly", bg)],
            selectforeground=[("readonly", ink)],
        )
        for prop, value in (
            ("background", bg),
            ("foreground", ink),
            ("selectBackground", ui.BLUE),
            ("selectForeground", ui.CARD),
        ):
            root.option_add("*TCombobox*Listbox." + prop, value)
        try:
            popup = root.tk.call("ttk::combobox::PopdownWindow", pick)
            root.tk.call(
                str(popup) + ".f.l", "configure", "-background", bg, "-foreground", ink
            )
        except tk.TclError:
            pass

        def caption():
            if os.name != "nt":
                return
            try:
                hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
                flag = ctypes.c_int(int(dark))
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    ctypes.c_void_p(hwnd), 20, ctypes.byref(flag), 4
                )
            except (OSError, AttributeError):
                pass

        root.after_idle(caption)

    dark = None
    next_theme_check = 0
    previous = None
    last_write = 0

    def refresh():
        nonlocal previous, last_write, dark, next_theme_check
        if time.monotonic() >= next_theme_check:
            next_theme_check = time.monotonic() + 1
            mode = dark_preference()
            if mode != dark:
                dark = mode
                paint(dark)
                previous = None
        stopping = unified and model.primary.deadline is not None
        view = model.update()
        if view is None:
            root.destroy()
            return False
        if stopping and model.primary.deadline is None and root.tray:
            root.tray.show()
        if view != previous:
            if unified and (not previous or view.advanced != previous.advanced):
                for divider, row in parts:
                    divider.pack_forget()
                    row.pack_forget()
                first = True
                for i, (divider, row) in enumerate(parts):
                    if model.visible(i):
                        if not first:
                            divider.pack(fill="x", padx=px(15))
                        row.pack(fill="x")
                        first = False
                more.config(text="Back" if model.advanced else "Advanced")
                subtitle.config(text=view.role)
                schedule_fit()
            if (
                not previous
                or view.expanded != previous.expanded
                or view.notice != previous.notice
            ):
                schedule_fit()
            status.config(text="●  " + view.status, fg=ui.tint(view.tone, dark))
            for i, b in enumerate(buttons):
                state, color, image = view.switch(i)
                enabled = bool(view.actions[i])
                color = ui.tint(color, dark)
                b.config(
                    text=state + "   ",
                    image=picture(image, color),
                    fg=ui.tint(ui.DIM, dark) if image == "switch-off" else color,
                    state="normal" if enabled or hub else "disabled",
                    takefocus=enabled,
                    disabledforeground=ui.tint(ui.DIM, dark),
                    cursor="hand2" if enabled else "arrow",
                )
                icons[i].config(
                    image=picture(
                        icons_used[i],
                        color if image == "switch-on" else ui.tint(ui.DIM, dark),
                    )
                )
            for i, item in enumerate(sub):
                if not previous or view.subtitles[i] != previous.subtitles[i]:
                    fit(item, view.subtitles[i], px(180 if i >= switches else 205))
            for j, box_pick in enumerate(picks):
                choices, choice, enabled = (
                    hub.selectors[j]
                    if hub
                    else (view.choices, view.choice, view.selectable)
                )
                if tuple(box_pick["values"]) != tuple(choices):
                    box_pick["values"] = choices
                if not controller.busy and box_pick.get() != choice:
                    box_pick.set(choice)
                box_pick.config(state="readonly" if enabled else "disabled")
            notice.config(text=view.notice)
            if view.notice:
                notice.pack(before=footer, fill="x", pady=(px(10), 0))
            else:
                notice.pack_forget()
            expand.config(text=view.disclosure)
            diagnostic.config(text=view.diagnostics)
            if view.expanded:
                diagnostic.pack(fill="x", pady=(px(10), 0))
            else:
                diagnostic.pack_forget()
            quitbtn.config(
                state="normal"
                if (hub and not unified) or view.actions[0]
                else "disabled"
            )
        if sys.platform != "darwin" and (not hub or unified) and (
            view != previous or time.monotonic() - last_write > 5
        ):
            current = view.primary if unified else view
            line = " | ".join(
                [
                    str(os.getpid()),
                    current.network,
                    *current.values,
                    current.choice,
                    current.message,
                ]
            )
            if (
                not previous
                or current.values != previous.values
                or current.message != previous.message
                or time.monotonic() - last_write > 5
            ):
                try:
                    (rootdir / "panel-state.txt").write_text(line, encoding="utf8")
                except OSError:
                    pass
                last_write = time.monotonic()
        previous = view
        return True

    timer = None

    def tick():
        nonlocal timer
        timer = None
        if refresh():
            if root.state() == "normal" and root.winfo_height() < px(400):
                root.after_idle(fit_window)
            timer = root.after(ui.TICK_MS, tick)

    def cancel_tick(event):
        if event.widget is root and timer is not None:
            root.after_cancel(timer)

    root.bind("<Destroy>", cancel_tick, add="+")

    def minimize():
        model.minimize()
        if root.tray:
            root.tray.hide()
        else:
            root.iconify()

    root.tray = None
    if notification:
        try:
            root.tray = notification(root, request_exit)
        except OSError:
            # When Explorer is unavailable, preserve taskbar access.
            root.tray = None
    root.protocol("WM_DELETE_WINDOW", minimize)
    controller.begin()
    tick()
    return model


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(cli(sys.argv[1]))
    if not (rootdir / "local.json").exists():
        messagebox.showerror("Audio Hub", "Complete setup first. See README.md.")
        sys.exit(1)
    main()
