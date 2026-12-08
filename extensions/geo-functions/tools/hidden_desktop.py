"""Windows only: run a program with real windows on a separate, invisible desktop, and press its keys.
The same helper as Location Maps uses in its tests; a copy, so the two extensions stay apart."""
import ctypes
import subprocess
from ctypes import wintypes as w

NAME = "geofunctions_shots"
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
u32 = ctypes.WinDLL("user32", use_last_error=True)
H = ctypes.c_void_p
WNDENUM = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
for name, res, args in (
        ("CreateDesktopW", H, (w.LPCWSTR, H, H, w.DWORD, w.DWORD, H)),
        ("EnumDesktopWindows", w.BOOL, (H, WNDENUM, w.LPARAM)),
        ("PostMessageW", w.BOOL, (w.HWND, w.UINT, w.WPARAM, w.LPARAM))):
    f = getattr(u32, name)
    f.restype, f.argtypes = res, args


class StartupInfo(ctypes.Structure):
    _fields_ = ([("cb", w.DWORD), ("r", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR)] + [(n, w.DWORD) for n in "abcdefgh"]
                + [("i", w.WORD), ("j", w.WORD), ("k", H), ("l", H), ("m", H), ("n", H)])


class ProcessInfo(ctypes.Structure):
    _fields_ = [("process", H), ("thread", H), ("pid", w.DWORD), ("tid", w.DWORD)]


class HiddenDesktop:
    def __init__(self):
        self.handle = u32.CreateDesktopW(NAME, None, None, 0, 0x10000000, None)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())

    def start(self, args, env):
        """Start a program there and return its process id."""
        si, pi = StartupInfo(), ProcessInfo()
        si.cb, si.desktop = ctypes.sizeof(si), NAME
        block = ctypes.create_unicode_buffer("\0".join(f"{a}={b}" for a, b in env.items()) + "\0\0")
        line = ctypes.create_unicode_buffer(subprocess.list2cmdline(args))
        if not k32.CreateProcessW(None, line, None, None, False, 0x400, block, None, ctypes.byref(si), ctypes.byref(pi)):
            raise ctypes.WinError(ctypes.get_last_error())
        return pi.pid

    def windows(self):
        """{handle: title} of the visible windows."""
        found = {}

        def each(hwnd, _):
            if u32.IsWindowVisible(w.HWND(hwnd)):
                text = ctypes.create_unicode_buffer(300)
                u32.GetWindowTextW(w.HWND(hwnd), text, 300)
                found[hwnd] = text.value
            return True
        u32.EnumDesktopWindows(self.handle, WNDENUM(each), 0)
        return found

    @staticmethod
    def key(hwnd, vk):
        u32.PostMessageW(hwnd, 0x100, vk, 1)
        u32.PostMessageW(hwnd, 0x101, vk, 0xC0000001)

    @staticmethod
    def click(hwnd, x, y, right=False):
        down, up, button = (0x204, 0x205, 2) if right else (0x201, 0x202, 1)
        for message, buttons in ((0x200, 0), (down, button), (up, 0)):
            u32.PostMessageW(hwnd, message, buttons, (y << 16) | x)
