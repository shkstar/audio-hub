"""Route the Windows Console and Multimedia defaults for one playback session."""

import ctypes as c
from contextlib import contextmanager
import json
from pathlib import Path
import uuid

CABLE = "CABLE Input (VB-Audio Virtual Cable)"
STATE = Path(__file__).with_name("output-restore.json")
ROLES = (0, 1)


def guid(value):
    return (c.c_byte * 16).from_buffer_copy(uuid.UUID(value).bytes_le)


ptr = c.c_void_p
uint = c.c_uint


def call(obj, slot, args=(), values=()):
    table = c.cast(obj, c.POINTER(c.POINTER(ptr))).contents
    result = c.WINFUNCTYPE(c.c_long, ptr, *args)(table[slot])(obj, *values)
    if slot != 2 and result < 0:
        raise OSError("Windows audio operation failed (%08x)" % (result & 0xFFFFFFFF))


@contextmanager
def interface(obj):
    try:
        yield obj
    finally:
        call(obj, 2)


def create(clsid, iid):
    obj = ptr()
    result = c.windll.ole32.CoCreateInstance(
        c.byref(guid(clsid)), None, 1, c.byref(guid(iid)), c.byref(obj)
    )
    if result < 0:
        raise OSError("Windows audio interface unavailable")
    return interface(obj)


def endpoint_id(device):
    value = ptr()
    call(device, 5, [ptr], [c.byref(value)])
    try:
        return c.wstring_at(value)
    finally:
        c.windll.ole32.CoTaskMemFree(value)


def friendly(device):
    props = ptr()
    call(device, 4, [uint, ptr], [0, c.byref(props)])
    with interface(props):
        key = (c.c_uint * 5)()
        c.memmove(key, guid("a45c254e-df1c-4efd-8020-67d146a850e0"), 16)
        key[4] = 14
        value = (c.c_uint64 * 3)()
        call(props, 5, [ptr, ptr], [c.byref(key), c.byref(value)])
        try:
            if value[0] & 65535 == 31:
                return c.wstring_at(c.c_void_p.from_buffer(value, 8))
        finally:
            c.windll.ole32.PropVariantClear(c.byref(value))


class Render:
    def __init__(self, enum):
        self.enum = enum

    def defaults(self):
        result = {}
        for role in ROLES:
            device = ptr()
            call(self.enum, 4, [uint, uint, ptr], [0, role, c.byref(device)])
            with interface(device):
                result[role] = endpoint_id(device)
        return result

    def active(self):
        devices = ptr()
        call(self.enum, 3, [uint, uint, ptr], [0, 1, c.byref(devices)])
        with interface(devices):
            count = uint()
            call(devices, 3, [ptr], [c.byref(count)])
            result = {}
            for n in range(count.value):
                d = ptr()
                call(devices, 4, [uint, ptr], [n, c.byref(d)])
                with interface(d):
                    result[endpoint_id(d)] = friendly(d)
            return result

    def set(self, role, endpoint):
        # IPolicyConfig.SetDefaultEndpoint. This interface is not a public Windows API.
        if role not in ROLES:
            raise ValueError("Unexpected audio role")
        with create(
            "870af99c-171d-4f9e-af0d-e63df40c2bc9",
            "f8679f50-850a-41cf-9c72-430f290290c8",
        ) as policy:
            call(policy, 13, [c.c_wchar_p, uint], [endpoint, role])


@contextmanager
def audio():
    ole = c.windll.ole32
    result = ole.CoInitializeEx(None, 0)
    if result < 0 and result != -2147417850:
        raise OSError("COM unavailable")
    try:
        with create(
            "bcde0395-e52f-467c-8e3d-c4579291692e",
            "a95664d2-9614-4f35-a746-de8db63617e6",
        ) as obj:
            yield Render(obj)
    finally:
        if result >= 0:
            ole.CoUninitialize()


class Route:
    def __init__(self, path=STATE):
        self.path = path
        self.engaged = False

    def restore(self, device):
        if not self.path.exists():
            return
        record = json.loads(self.path.read_text(encoding="utf8"))
        cable = record["cable"]
        current = device.defaults()
        active = device.active()
        for role in ROLES:
            target = record["before"][str(role)]
            if current[role] != cable or target == cable:
                continue
            if target not in active:
                raise OSError(
                    "Reconnect your previous output or select another in Windows."
                )
            device.set(role, target)
        actual = device.defaults()
        if any(actual[r] == cable and record["before"][str(r)] != cable for r in ROLES):
            raise OSError("Check the Windows playback device.")
        self.path.unlink(missing_ok=True)

    def apply(self, device, enabled):
        if not enabled:
            self.engaged = False
            self.restore(device)
            return
        if self.engaged:
            return
        if self.path.exists():
            record = json.loads(self.path.read_text(encoding="utf8"))
            if all(x == record["cable"] for x in device.defaults().values()):
                self.engaged = True
                return
            self.restore(device)
        cables = [k for k, name in device.active().items() if name == CABLE]
        if len(cables) != 1:
            raise OSError("Check CABLE Input in Windows Sound settings.")
        cable = cables[0]
        before = device.defaults()
        if any(value != cable for value in before.values()):
            temp = self.path.with_suffix(".tmp")
            temp.write_text(
                json.dumps(dict(cable=cable, before=before)), encoding="utf8"
            )
            temp.replace(self.path)
            try:
                for role in ROLES:
                    if before[role] != cable:
                        device.set(role, cable)
                if any(value != cable for value in device.defaults().values()):
                    raise OSError("Windows did not switch to CABLE Input.")
            except Exception:
                self.restore(device)
                raise
        self.engaged = True

    def sync(self, enabled):
        if (enabled and self.engaged) or (not enabled and not self.path.exists()):
            self.engaged = enabled
            return ""
        try:
            with audio() as device:
                self.apply(device, enabled)
        except (OSError, ValueError, TypeError, KeyError) as error:
            return "Output switch failed. " + str(error)[:95]
        return ""
