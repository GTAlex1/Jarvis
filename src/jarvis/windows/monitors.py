"""Read active Windows display paths and EDID when the driver exposes them."""
import ctypes as c
from ctypes import wintypes as w

from jarvis.windows.tray import bind


class DisplayDevice(c.Structure):
    _fields_ = [("size", w.DWORD), ("name", w.WCHAR * 32), ("description", w.WCHAR * 128),
                ("state", w.DWORD), ("identifier", w.WCHAR * 128), ("key", w.WCHAR * 128)]


def read_edid(data):
    if len(data) < 128 or data[:8] != b"\x00\xff\xff\xff\xff\xff\xff\x00" or sum(data[:128]) % 256:
        return "", ""
    vendor = int.from_bytes(data[8:10], "big")
    codes = [(vendor >> shift) & 31 for shift in (10, 5, 0)]
    manufacturer = "".join(chr(64 + value) for value in codes) if all(1 <= part <= 26 for part in codes) else ""
    model = ""
    for offset in range(54, 126, 18):
        if data[offset:offset + 5] == bytes((0, 0, 0, 0xfc, 0)):
            model = data[offset + 5:offset + 18].partition(b"\n")[0].decode("ascii", errors="replace").strip()
            break
    return manufacturer, model


def edid_from_interface(identifier):
    import winreg

    parts = identifier.removeprefix("\\\\?\\").split("#")
    if len(parts) < 4 or parts[0].casefold() != "display":
        return "", ""
    if any(not part or "\\" in part or "/" in part for part in parts[1:3]):
        return "", ""
    key = "\\".join(("SYSTEM", "CurrentControlSet", "Enum", *parts[:3], "Device Parameters"))
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
            data, kind = winreg.QueryValueEx(handle, "EDID")
            return read_edid(data) if kind == winreg.REG_BINARY else ("", "")
    except OSError:
        return "", ""


class DisplayMetadata:
    def __init__(self, user):
        self.devices = bind(user, "EnumDisplayDevicesW",
                            [w.LPCWSTR, w.DWORD, c.POINTER(DisplayDevice), w.DWORD], w.BOOL)
        self.monitor_for_window = bind(user, "MonitorFromWindow", [w.HWND, w.DWORD], w.HMONITOR)
        shcore = c.WinDLL("shcore")
        self.dpi = bind(shcore, "GetDpiForMonitor",
                        [w.HMONITOR, c.c_int, c.POINTER(w.UINT), c.POINTER(w.UINT)], c.c_long)

    def describe(self, handle, display):
        matches = []
        for number in range(16):
            data = DisplayDevice(c.sizeof(DisplayDevice))
            if not self.devices(display, number, c.byref(data), 1):  # EDD_GET_DEVICE_INTERFACE_NAME
                break
            if data.state & 1:  # DISPLAY_DEVICE_ACTIVE
                matches.append((data.identifier, data.description))
        x, y = w.UINT(), w.UINT()
        dpi = x.value if self.dpi(handle, 0, c.byref(x), c.byref(y)) == 0 else None
        if len(matches) != 1:
            return "", "", "", dpi
        identifier, description = matches[0]
        manufacturer, model = edid_from_interface(identifier)
        return identifier.casefold(), model or description, manufacturer, dpi
