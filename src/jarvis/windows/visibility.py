"""Use desktop window attributes to distinguish application windows from helpers."""
import ctypes as c
from ctypes import wintypes as w

from jarvis.windows.tray import bind

APP_WINDOW = 0x00040000
TOOL_WINDOW = 0x00000080
NO_ACTIVATE = 0x08000000


def manageable(style, owned, cloaked, minimised, area):
    if cloaked or style & TOOL_WINDOW:
        return False
    if not style & APP_WINDOW and (style & NO_ACTIVATE or owned):
        return False
    return minimised or area


class WindowsVisibility:
    def __init__(self, user):
        self.style = bind(user, "GetWindowLongPtrW", [w.HWND, c.c_int], c.c_ssize_t)
        self.related = bind(user, "GetWindow", [w.HWND, w.UINT], w.HWND)
        compositor = c.WinDLL("dwmapi")
        self.attributes = bind(compositor, "DwmGetWindowAttribute",
                               [w.HWND, w.DWORD, w.LPVOID, w.DWORD], c.c_long)
        self.user = user

    def accepts(self, handle):
        if not self.user.IsWindowVisible(handle):
            return False
        cloaked = w.DWORD()
        status = self.attributes(handle, 14, c.byref(cloaked), c.sizeof(cloaked))  # DWMWA_CLOAKED
        rect = w.RECT()
        area = bool(self.user.GetWindowRect(handle, c.byref(rect))) and (
            rect.right > rect.left and rect.bottom > rect.top
        )
        owner = self.related(handle, 4)  # GW_OWNER
        return manageable(self.style(handle, -20), bool(owner and self.user.IsWindowVisible(owner)),
                          status == 0 and bool(cloaked.value), bool(self.user.IsIconic(handle)), area)
