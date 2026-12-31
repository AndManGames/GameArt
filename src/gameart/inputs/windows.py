"""Win32 cursor and opt-in relative mouse input. Only imported on Windows."""

import ctypes as ct
import math
from contextlib import contextmanager
from ctypes import wintypes as win

user = ct.WinDLL("user32", use_last_error=True)
WM_INPUT = 0x00FF
RID_INPUT = 0x10000003
RIDEV_INPUTSINK = 0x100
RIDEV_REMOVE = 1


class Device(ct.Structure):
    _fields_ = [
        ("page", win.USHORT),
        ("usage", win.USHORT),
        ("flags", win.DWORD),
        ("hwnd", win.HWND),
    ]


class Header(ct.Structure):
    _fields_ = [
        ("kind", win.DWORD),
        ("size", win.DWORD),
        ("device", win.HANDLE),
        ("param", win.WPARAM),
    ]


class MousePacket(ct.Structure):
    _fields_ = [
        ("header", Header),
        ("flags", win.USHORT),
        ("buttons", win.ULONG),
        ("raw_buttons", win.ULONG),
        ("dx", win.LONG),
        ("dy", win.LONG),
        ("extra", win.ULONG),
    ]


user.CreateWindowExW.restype = win.HWND
user.CreateWindowExW.argtypes = [
    win.DWORD,
    win.LPCWSTR,
    win.LPCWSTR,
    win.DWORD,
    ct.c_int,
    ct.c_int,
    ct.c_int,
    ct.c_int,
    win.HWND,
    win.HMENU,
    win.HINSTANCE,
    win.LPVOID,
]
user.DestroyWindow.argtypes = [win.HWND]
user.PeekMessageW.argtypes = [ct.POINTER(win.MSG), win.HWND, win.UINT, win.UINT, win.UINT]
user.GetRawInputData.argtypes = [win.HANDLE, win.UINT, win.LPVOID, ct.POINTER(win.UINT), win.UINT]
user.GetRawInputData.restype = win.UINT


def cursor():
    point = win.POINT()
    if not user.GetPhysicalCursorPos(ct.byref(point)):
        raise ct.WinError(ct.get_last_error())
    return point.x, point.y


def _register(hwnd, flags):
    device = Device(1, 2, flags, hwnd)  # Generic Desktop / Mouse, never keyboard
    if not user.RegisterRawInputDevices(ct.byref(device), 1, ct.sizeof(Device)):
        raise ct.WinError(ct.get_last_error())


@contextmanager
def relative_mouse():
    """Drain mouse deltas on the recording thread, even while the game has focus."""
    hwnd = user.CreateWindowExW(0, "STATIC", None, 0, 0, 0, 0, 0, -3, None, None, None)
    if not hwnd:
        raise ct.WinError(ct.get_last_error())
    x = y = 0.0
    message = win.MSG()
    packet = MousePacket()

    def position():
        nonlocal x, y
        dx = dy = 0
        while user.PeekMessageW(ct.byref(message), hwnd, WM_INPUT, WM_INPUT, 1):
            size = win.UINT(ct.sizeof(packet))
            copied = user.GetRawInputData(
                message.lParam, RID_INPUT, ct.byref(packet), ct.byref(size), ct.sizeof(Header)
            )
            user.DispatchMessageW(ct.byref(message))
            if copied == ct.sizeof(packet) and packet.header.kind == 0 and not packet.flags & 1:
                dx += packet.dx
                dy += packet.dy
        # Gently recentre with distance travelled (not time) to limit drift on
        # extended turns. A stationary mouse must stay stationary for dwell marks.
        decay = math.exp(-math.hypot(dx, dy) / 4000)
        x, y = decay * x + dx, decay * y + dy
        return round(x, 2), round(y, 2)

    try:
        _register(hwnd, RIDEV_INPUTSINK)
        try:
            yield position
        finally:
            _register(None, RIDEV_REMOVE)
    finally:
        user.DestroyWindow(hwnd)
