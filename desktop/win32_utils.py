"""Win32 window style, click-through, cursor tracking, and global hotkey helpers."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import threading
from typing import Callable

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040

HWND_TOPMOST = -1
SPI_GETWORKAREA = 0x0030
SW_HIDE = 0
SW_SHOWNA = 8

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
WM_NCLBUTTONDOWN = 0x00A1
HTCAPTION = 2

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000

VK_H = 0x48
VK_X = 0x58
VK_M = 0x4D
VK_D = 0x44
VK_P = 0x50
VK_R = 0x52
VK_Y = 0x59
VK_SPACE = 0x20
VK_LBUTTON = 0x01
VK_OEM_3 = 0xC0  # '`' / '~'
VK_OEM_4 = 0xDB  # '['
VK_OEM_6 = 0xDD  # ']'
VK_OEM_MINUS = 0xBD  # '-'

LONG_PTR = ctypes.c_ssize_t

user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LONG_PTR]
user32.SetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_uint,
]
user32.SetWindowPos.restype = wintypes.BOOL
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.GetCursorPos.restype = wintypes.BOOL
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowRect.restype = wintypes.BOOL
user32.SystemParametersInfoW.argtypes = [
    ctypes.c_uint,
    ctypes.c_uint,
    ctypes.c_void_p,
    ctypes.c_uint,
]
user32.SystemParametersInfoW.restype = wintypes.BOOL
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_uint, ctypes.c_uint]
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype = wintypes.BOOL
user32.GetMessageW.argtypes = [
    ctypes.POINTER(wintypes.MSG),
    wintypes.HWND,
    ctypes.c_uint,
    ctypes.c_uint,
]
user32.GetMessageW.restype = ctypes.c_int
user32.PostThreadMessageW.argtypes = [
    wintypes.DWORD,
    ctypes.c_uint,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.PostThreadMessageW.restype = wintypes.BOOL
user32.ReleaseCapture.argtypes = []
user32.ReleaseCapture.restype = wintypes.BOOL
user32.SendMessageW.argtypes = [
    wintypes.HWND,
    ctypes.c_uint,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.SendMessageW.restype = LONG_PTR
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL
user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindowAsync.restype = wintypes.BOOL
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short


def fast_show_hide(hwnd: int, show: bool) -> None:
    """Immediately show (no-activate) or hide a top-level Win32 window without blocking."""
    if not hwnd:
        return
    user32.ShowWindowAsync(hwnd, SW_SHOWNA if show else SW_HIDE)


def get_screen_size() -> tuple[int, int]:
    """Return primary display width and height in physical pixels."""
    return int(user32.GetSystemMetrics(0) or 1920), int(user32.GetSystemMetrics(1) or 1080)


def get_cursor_pos() -> tuple[int, int] | None:
    """Return current screen cursor position (x, y) in physical pixels."""
    pt = wintypes.POINT()
    if user32.GetCursorPos(ctypes.byref(pt)):
        return int(pt.x), int(pt.y)
    return None


def is_left_mouse_down() -> bool:
    """Return True while the physical left mouse button is held down."""
    return bool(user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000)


def apply_stealth_ex_styles(hwnd: int, click_through: bool, hide_from_alt_tab: bool = True) -> None:
    """Apply layered, optional click-through, and optional tool-window extended styles."""
    if not hwnd:
        return
    style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    was_tool = bool(style & WS_EX_TOOLWINDOW)
    visible = bool(user32.IsWindowVisible(hwnd))

    style |= WS_EX_LAYERED
    if click_through:
        style |= WS_EX_TRANSPARENT
    else:
        style &= ~WS_EX_TRANSPARENT

    if hide_from_alt_tab:
        style |= WS_EX_TOOLWINDOW
        style &= ~WS_EX_APPWINDOW

    # Toggle visibility once when enabling WS_EX_TOOLWINDOW so Taskbar drops the button immediately
    needs_taskbar_refresh = hide_from_alt_tab and not was_tool and visible
    if needs_taskbar_refresh:
        user32.ShowWindow(hwnd, SW_HIDE)

    user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style)
    if needs_taskbar_refresh:
        user32.ShowWindow(hwnd, SW_SHOWNA)
        user32.SetWindowPos(
            hwnd,
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED,
        )


def start_native_drag(hwnd: int) -> None:
    """Initiate native Windows titlebar-style drag on a frameless window."""
    if not hwnd:
        return
    user32.ReleaseCapture()
    user32.SendMessageW(hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0)


def is_cursor_inside_window(hwnd: int, padding: int = 4) -> bool:
    """Return True if the mouse cursor currently lies within the given window bounds."""
    if not hwnd:
        return False
    pt = wintypes.POINT()
    rect = wintypes.RECT()
    if not user32.GetCursorPos(ctypes.byref(pt)):
        return False
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return False
    return (
        (rect.left - padding) <= pt.x <= (rect.right + padding)
        and (rect.top - padding) <= pt.y <= (rect.bottom + padding)
    )


def get_work_area() -> tuple[int, int, int, int]:
    """Return primary monitor working area (left, top, right, bottom) in physical pixels."""
    rect = wintypes.RECT()
    if user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
        return rect.left, rect.top, rect.right, rect.bottom
    return 0, 0, 1920, 1040


def set_window_rect_physical(hwnd: int, x: int, y: int, width: int, height: int) -> None:
    """Move and resize a window in physical screen coordinates while staying topmost."""
    if not hwnd:
        return
    user32.SetWindowPos(
        hwnd,
        HWND_TOPMOST,
        int(x),
        int(y),
        int(width),
        int(height),
        SWP_NOACTIVATE,
    )


def get_window_rect_physical(hwnd: int) -> tuple[int, int, int, int] | None:
    """Return (x, y, width, height) in physical pixels."""
    if not hwnd:
        return None
    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


class GlobalHotkeyManager:
    """Registers system-wide Win32 hotkeys on a dedicated message-loop thread."""

    def __init__(self) -> None:
        self._bindings: dict[int, tuple[int, int, Callable[[], None]]] = {}
        self._next_id = 1
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None
        self._ready = threading.Event()

    def register(self, modifiers: int, vk: int, callback: Callable[[], None]) -> int:
        hk_id = self._next_id
        self._next_id += 1
        self._bindings[hk_id] = (modifiers, vk, callback)
        return hk_id

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._ready.clear()
        self._thread = threading.Thread(target=self._run_loop, name="StealthHotkeys", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=2.0)

    def stop(self) -> None:
        if self._thread_id:
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

    def _run_loop(self) -> None:
        self._thread_id = kernel32.GetCurrentThreadId()
        registered_ids: list[int] = []
        for hk_id, (mods, vk, _) in self._bindings.items():
            if user32.RegisterHotKey(None, hk_id, mods | MOD_NOREPEAT, vk):
                registered_ids.append(hk_id)
        self._ready.set()

        msg = wintypes.MSG()
        while True:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:
                break
            if msg.message == WM_HOTKEY:
                entry = self._bindings.get(int(msg.wParam))
                if entry:
                    try:
                        entry[2]()
                    except Exception:
                        pass

        for hk_id in registered_ids:
            user32.UnregisterHotKey(None, hk_id)
