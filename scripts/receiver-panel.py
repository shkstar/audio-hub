#!/usr/bin/python3
"""GTK adapter for the shared Audio Hub panel."""

import sys
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk, GdkPixbuf, Pango
from hub_ui import Controller
import presentation as ui

CSS = f"""
.hub-window, .hub {{ background: {ui.BG}; color:{ui.INK}; }}
.hub label {{color:{ui.INK};font-size:15px;}}
.hub .heading {{font-size:20px;font-weight:bold;}}
.hub .small {{font-size:13px;color:{ui.DIM};}}
.hub .notice {{color:{ui.WARM};}}
.hub .group {{background:{ui.CARD};border:1px solid {ui.BORDER};border-radius:12px;}}
.hub .group separator {{background:{ui.BORDER};min-height:1px;}}
.hub button.control {{background:transparent;box-shadow:none;border:0;border-radius:6px;padding:4px;}}
.hub button.control:hover {{background:#e7eefb;}}
.hub button.control label {{font-size:13px;color:{ui.DIM};text-shadow:none;}}
.hub button.control:disabled {{opacity:0.72;}}
.hub button.expand label {{color:{ui.BLUE};font-size:14px;font-weight:bold;}}
.hub combobox button {{background:{ui.BG};border:1px solid {ui.BORDER};box-shadow:none;}}
.hub combobox button, .hub combobox button *, .hub combobox button label {{font-size:14px;color:{ui.INK};text-shadow:none;}}
"""


class Panel(Gtk.ApplicationWindow):
    def __init__(self, app, controller=None, dark_preference=None, hub=None):
        super().__init__(application=app, title=ui.TITLE)
        self.hub = hub
        self.rows, self.used = (hub.rows, hub.icons) if hub else (ui.ROWS, ui.ICONS)
        self.unified = hasattr(hub, "change_page")
        self.switches = hub.switches if self.unified else (4 if hub else 3)
        self.parts = []
        self.picks = []
        self.model = hub or ui.Presenter(controller or Controller(), False)
        self.previous = None
        self.images = {}
        self.sync = True
        self.get_style_context().add_class("hub-window")
        self.css = Gtk.CssProvider()
        self.dark = None
        self.dark_preference = dark_preference
        self.desktop = None
        schemas = Gio.SettingsSchemaSource.get_default()
        schema = (
            schemas.lookup("org.gnome.desktop.interface", True) if schemas else None
        )
        if schema and schema.has_key("color-scheme"):
            self.desktop = Gio.Settings.new_full(schema, None, None)
        Gtk.StyleContext.add_provider_for_screen(
            self.get_screen(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self.set_icon(self.picture("logo"))
        self.set_resizable(False)
        self.set_default_size(ui.WIDTH, -1)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.get_style_context().add_class("hub")
        outer.set_margin_start(ui.PADDING)
        outer.set_margin_end(ui.PADDING)
        outer.set_margin_top(16)
        outer.set_margin_bottom(16)
        self.add(outer)
        top = Gtk.Box(spacing=12)
        top.set_margin_bottom(16)
        outer.add(top)
        top.add(Gtk.Image.new_from_pixbuf(self.picture("logo")))
        labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        labels.add(self.label(ui.TITLE, "heading"))
        self.role_label = self.label(self.model.role, "small")
        labels.add(self.role_label)
        top.pack_start(labels, True, True, 0)
        self.status = self.label("", "small")
        top.add(self.status)
        group = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        group.get_style_context().add_class("group")
        outer.add(group)
        self.controls = []
        self.sub = []
        self.icons = []
        for i, name in enumerate(self.rows):
            if i:
                divider = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
                divider.set_margin_start(15)
                divider.set_margin_end(15)
                group.add(divider)
            row = Gtk.Box(spacing=13)
            row.set_size_request(-1, ui.ROW_HEIGHT)
            row.set_margin_start(16)
            row.set_margin_end(12)
            group.add(row)
            self.parts.append((divider if i else None, row))
            icon = Gtk.Image.new_from_pixbuf(self.picture(self.used[i], ui.DIM))
            row.add(icon)
            self.icons.append(icon)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            labels.set_valign(Gtk.Align.CENTER)
            title = self.label("")
            title.set_markup("<b>" + name + "</b>")
            labels.add(title)
            subtitle = self.label("", "small")
            subtitle.set_ellipsize(Pango.EllipsizeMode.END)
            subtitle.set_max_width_chars(23)
            labels.add(subtitle)
            self.sub.append(subtitle)
            row.pack_start(labels, True, True, 0)
            if i < self.switches:
                b = self.button(lambda _, i=i: self.action(i))
                b.get_accessible().set_name(name)
                content = Gtk.Box(spacing=10)
                text = self.label("")
                pic = Gtk.Image()
                content.add(text)
                content.add(pic)
                b.add(content)
                row.add(b)
                self.controls.append((b, text, pic))
            else:
                self.pick = Gtk.ComboBoxText()
                self.pick.set_valign(Gtk.Align.CENTER)
                self.pick.set_size_request(126, -1)
                self.pick.get_accessible().set_name(name)
                for cell in self.pick.get_cells():
                    cell.set_property("ellipsize", Pango.EllipsizeMode.END)
                    cell.set_property("max-width-chars", 13)
                self.picks.append(self.pick)
                self.pick.connect("changed", self.choose)
                row.add(self.pick)
        self.notice = self.paragraph(outer)
        self.notice.get_style_context().add_class("notice")
        footer = Gtk.Box()
        footer.set_margin_top(13)
        outer.add(footer)
        self.expand = self.button(self.disclose)
        self.expand.get_style_context().add_class("expand")
        footer.add(self.expand)
        if self.unified:
            self.more = self.button(self.change_page)
            self.more.get_style_context().add_class("expand")
            self.more.set_margin_start(10)
            footer.add(self.more)
        self.quitbtn = self.button(lambda _: self.model.disconnect())
        self.quitbtn.set_label(ui.EXIT)
        footer.pack_end(self.quitbtn, False, False, 0)
        self.details = self.paragraph(outer)
        self.connect("delete-event", self.minimize)
        self.model.c.begin()
        self.tick()
        self.timer = GLib.timeout_add(ui.TICK_MS, self.tick)
        self.connect("destroy", self.remove_timer)

    def remove_timer(self, *args):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None

    def picture(self, name, color=ui.BLUE):
        if (name, color) not in self.images:
            loader = GdkPixbuf.PixbufLoader.new_with_type("png")
            loader.write(ui.artwork(name, color))
            loader.close()
            self.images[name, color] = loader.get_pixbuf()
        return self.images[name, color]

    def label(self, text, style=None):
        label = Gtk.Label(label=text, xalign=0)
        if style:
            label.get_style_context().add_class(style)
        return label

    def paragraph(self, parent):
        label = self.label("", "small")
        label.set_line_wrap(True)
        label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        label.set_max_width_chars(48)
        label.set_margin_top(10)
        label.set_no_show_all(True)
        parent.add(label)
        return label

    def button(self, handler):
        b = Gtk.Button()
        b.get_style_context().add_class("control")
        b.set_valign(Gtk.Align.CENTER)
        b.connect("clicked", handler)
        return b

    def change_page(self, *args):
        self.model.change_page()
        self.tick()

    def disclose(self, *args):
        self.model.expanded = not self.model.expanded
        self.tick()

    def minimize(self, *args):
        self.model.minimize()
        self.iconify()
        return True

    def confirm(self, text):
        dlg = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text=text,
        )
        dlg.set_default_response(Gtk.ResponseType.CANCEL)
        ok = dlg.run() == Gtk.ResponseType.OK
        dlg.destroy()
        return ok

    def action(self, i):
        self.model.toggle(i, self.confirm)
        self.tick()

    def choose(self, b):
        if not self.sync:
            if self.hub:
                self.hub.choose_at(self.picks.index(b), b.get_active_text())
            else:
                self.model.choose(b.get_active_text())

    def update_theme(self):
        settings = Gtk.Settings.get_default()
        mode = (
            self.dark_preference()
            if self.dark_preference
            else ui.desktop_dark(
                self.desktop.get_string("color-scheme") if self.desktop else "default",
                settings.get_property("gtk-theme-name"),
                settings.get_property("gtk-application-prefer-dark-theme"),
            )
        )
        if self.dark == mode:
            return
        self.dark = mode
        css = CSS
        if mode:
            for light, dark in ui.DARK.items():
                css = css.replace(light, dark)
        self.css.load_from_data(css.encode())
        self.previous = None
        for i in range(self.switches, len(self.rows)):
            self.icons[i].set_from_pixbuf(
                self.picture(self.used[i], ui.tint(ui.DIM, mode))
            )

    def tick(self):
        self.update_theme()
        v = self.model.update()
        if v is None:
            self.destroy()
            return False
        if self.previous == v:
            return True
        if self.unified and (not self.previous or self.previous.advanced != v.advanced):
            self.more.set_label("Back" if v.advanced else "Advanced")
            self.role_label.set_text(v.role)
            first = True
            for i, (divider, row) in enumerate(self.parts):
                visible = self.model.visible(i)
                if divider:
                    divider.set_no_show_all(True)
                    divider.set_visible(visible and not first)
                row.set_no_show_all(False)
                if visible:
                    row.show_all()
                    first = False
                else:
                    row.hide()
                    row.set_no_show_all(True)
            self.resize(ui.WIDTH, 1)
        self.status.set_markup(
            f'<span foreground="{ui.tint(v.tone, self.dark)}"><b>●  {v.status}</b></span>'
        )
        for i, (b, text, pic) in enumerate(self.controls):
            state, color, image = v.switch(i)
            color = ui.tint(color, self.dark)
            fg = color if image == "switch-on" else ui.tint(ui.DIM, self.dark)
            text.set_markup(
                f'<span foreground="{fg}"><b>{GLib.markup_escape_text(state)}</b></span>'
            )
            b.get_accessible().set_name(self.rows[i] + " " + state)
            b.set_sensitive(bool(v.actions[i]))
            pic.set_from_pixbuf(self.picture(image, color))
            self.icons[i].set_from_pixbuf(self.picture(self.used[i], fg))
        for label, desc in zip(self.sub, v.subtitles):
            label.set_text(desc)
            label.set_tooltip_text(desc)
        self.sync = True
        for j, pick in enumerate(self.picks):
            choices, choice, enabled = (
                self.hub.selectors[j]
                if self.hub
                else (v.choices, v.choice, v.selectable)
            )
            if getattr(pick, "items", None) != tuple(choices):
                pick.remove_all()
                for item in choices:
                    pick.append_text(item)
                pick.items = tuple(choices)
            if not self.model.c.busy:
                pick.set_active(choices.index(choice))
            pick.set_sensitive(enabled)
        self.sync = False
        self.quitbtn.set_sensitive(
            bool((self.hub and not self.unified) or v.actions[0])
        )
        self.notice.set_text(v.notice)
        self.notice.set_visible(bool(v.notice))
        self.expand.set_label(v.disclosure)
        self.details.set_text(v.diagnostics)
        self.details.set_visible(v.expanded)
        self.previous = v
        return True


def activate(app):
    wins = app.get_windows()
    from unified import Unified

    win = wins[0] if wins else Panel(app, hub=Unified(Controller(), False))
    win.show_all()
    win.deiconify()
    win.present()


if __name__ == "__main__":
    app = Gtk.Application(application_id="local.audiohub.Receiver")
    app.connect("activate", activate)
    app.run([sys.argv[0]])
