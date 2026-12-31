"""Windows notification icon. All Win32 messages run on Tk's UI thread."""

import ctypes as c
from ctypes import wintypes as w
from collections import deque

import presentation as ui

user = c.WinDLL("user32", use_last_error=True)
kernel = c.WinDLL("kernel32", use_last_error=True)
shell = c.WinDLL("shell32", use_last_error=True)
PTR = c.c_void_p
LRESULT = c.c_ssize_t
WNDPROC = c.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
WINDOW = "AudioHub.Desktop.Notification"
APP_ID = "AudioHub.Desktop.Panel"
MESSAGE, RESTORE = 0x8001, 0x8002
OPEN, EXIT = 1, 2


class WindowClass(c.Structure):
    _fields_ = [
        ("style", w.UINT),
        ("proc", WNDPROC),
        ("class_extra", c.c_int),
        ("window_extra", c.c_int),
        ("instance", PTR),
        ("icon", PTR),
        ("cursor", PTR),
        ("brush", PTR),
        ("menu", w.LPCWSTR),
        ("name", w.LPCWSTR),
    ]


class IconData(c.Structure):
    _fields_ = [
        ("size", w.DWORD),
        ("hwnd", w.HWND),
        ("id", w.UINT),
        ("flags", w.UINT),
        ("callback", w.UINT),
        ("icon", PTR),
        ("tip", w.WCHAR * 128),
        ("state", w.DWORD),
        ("mask", w.DWORD),
        ("info", w.WCHAR * 256),
        ("version", w.UINT),
        ("title", w.WCHAR * 64),
        ("info_flags", w.DWORD),
        ("guid", c.c_byte * 16),
        ("balloon", PTR),
    ]


def api(lib, name, result, *args):
    f = getattr(lib, name)
    f.restype = result
    f.argtypes = args
    return f


instance = api(kernel, "GetModuleHandleW", PTR, w.LPCWSTR)(None)
register = api(user, "RegisterClassW", w.ATOM, c.POINTER(WindowClass))
unregister = api(user, "UnregisterClassW", w.BOOL, w.LPCWSTR, PTR)
create = api(
    user,
    "CreateWindowExW",
    w.HWND,
    w.DWORD,
    w.LPCWSTR,
    w.LPCWSTR,
    w.DWORD,
    c.c_int,
    c.c_int,
    c.c_int,
    c.c_int,
    PTR,
    PTR,
    PTR,
    PTR,
)
default = api(user, "DefWindowProcW", LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
destroy = api(user, "DestroyWindow", w.BOOL, w.HWND)
notify = api(shell, "Shell_NotifyIconW", w.BOOL, w.DWORD, c.POINTER(IconData))
make_icon = api(
    user,
    "CreateIconFromResourceEx",
    PTR,
    c.c_char_p,
    w.DWORD,
    w.BOOL,
    w.DWORD,
    c.c_int,
    c.c_int,
    w.UINT,
)
free_icon = api(user, "DestroyIcon", w.BOOL, PTR)
post = api(user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
find = api(user, "FindWindowW", w.HWND, w.LPCWSTR, w.LPCWSTR)
foreground = api(user, "SetForegroundWindow", w.BOOL, w.HWND)
menu_new = api(user, "CreatePopupMenu", PTR)
menu_item = api(user, "AppendMenuW", w.BOOL, PTR, w.UINT, c.c_size_t, w.LPCWSTR)
menu_track = api(
    user, "TrackPopupMenu", w.UINT, PTR, w.UINT, c.c_int, c.c_int, c.c_int, w.HWND, PTR
)
menu_free = api(user, "DestroyMenu", w.BOOL, PTR)
cursor = api(user, "GetCursorPos", w.BOOL, c.POINTER(w.POINT))
taskbar_created = api(user, "RegisterWindowMessageW", w.UINT, w.LPCWSTR)(
    "TaskbarCreated"
)


def identify():
    api(shell, "SetCurrentProcessExplicitAppUserModelID", c.c_long, w.LPCWSTR)(APP_ID)


def restore_existing(name=WINDOW):
    hwnd = find(name, None)
    if not hwnd:
        return False
    pid = w.DWORD()
    api(user, "GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))(
        hwnd, c.byref(pid)
    )
    if pid.value:
        user.AllowSetForegroundWindow(pid.value)
    return bool(post(hwnd, RESTORE, 0, 0))


class Tray:
    def __init__(self, root, on_exit, name=WINDOW):
        self.root = root
        self.on_exit = on_exit
        self.events = deque()
        self.closed = False
        self.timer = None
        self.hwnd = self.icon = None
        self.added = False
        self.name = name
        self.callback = WNDPROC(self.message)
        wc = WindowClass(proc=self.callback, instance=instance, name=name)
        if not register(c.byref(wc)):
            raise c.WinError(c.get_last_error())
        try:
            # An invisible top-level window receives TaskbarCreated after Explorer restarts.
            self.hwnd = create(
                0x80, name, "", 0, 0, 0, 0, 0, None, None, instance, None
            )
            if not self.hwnd:
                raise c.WinError(c.get_last_error())
            size = max(16, user.GetSystemMetrics(49))
            data = ui.artwork("logo", ui.BLUE, size / 40)
            self.icon = make_icon(data, len(data), True, 0x30000, size, size, 0)
            if not self.icon:
                raise c.WinError(c.get_last_error())
            self.data = IconData(
                size=c.sizeof(IconData),
                hwnd=self.hwnd,
                id=1,
                flags=7,
                callback=MESSAGE,
                icon=self.icon,
                tip=ui.TITLE,
            )
            self.ensure()
            self.timer = root.after(100, self.pump)
            root.bind("<Destroy>", self.on_destroy, add="+")
        except Exception:
            self.close()
            raise

    def ensure(self):
        if self.closed:
            return False
        if self.added and notify(1, c.byref(self.data)):
            return True
        self.added = bool(
            notify(0, c.byref(self.data)) or notify(1, c.byref(self.data))
        )
        return self.added

    def menu(self, hwnd):
        menu = menu_new()
        if not menu:
            return OPEN
        try:
            menu_item(menu, 0, OPEN, "Open Audio Hub")
            menu_item(menu, 0x800, 0, None)
            menu_item(menu, 0, EXIT, "Exit")
            pt = w.POINT()
            cursor(c.byref(pt))
            foreground(hwnd)
            choice = menu_track(menu, 0x100 | 0x2 | 0x20, pt.x, pt.y, 0, hwnd, None)
            post(hwnd, 0, 0, 0)
            return choice
        finally:
            menu_free(menu)

    def message(self, hwnd, msg, wp, lp):
        if msg == RESTORE:
            self.events.append(OPEN)
        elif msg == MESSAGE:
            if lp in (0x202, 0x400, 0x401):  # left click or keyboard selection
                self.events.append(OPEN)
            elif lp == 0x205:
                choice = self.menu(hwnd)
                if choice:
                    self.events.append(choice)
        elif msg == taskbar_created and msg:
            self.events.append("reload")
        elif msg != 0x10:
            return default(hwnd, msg, wp, lp)
        return 0

    def show(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide(self):
        # Never strand the panel without a way to restore it.
        if self.ensure():
            self.root.withdraw()
        else:
            self.root.iconify()

    def pump(self):
        while self.events and not self.closed:
            event = self.events.popleft()
            if event == OPEN:
                self.show()
            elif event == EXIT:
                self.on_exit()
            elif event == "reload" and not self.ensure():
                self.show()
        if not self.closed:
            self.timer = self.root.after(100, self.pump)

    def on_destroy(self, event):
        if event.widget is self.root:
            self.close()

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.timer:
            self.root.after_cancel(self.timer)
        if self.added:
            notify(2, c.byref(self.data))
        if self.hwnd:
            destroy(self.hwnd)
        if self.icon:
            free_icon(self.icon)
        unregister(self.name, instance)
