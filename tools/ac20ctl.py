#!/usr/bin/env python
"""ac20ctl - drive the running Archicad 20.

By default, model commands talk to the native AC20 Bridge add-on over a
localhost JSON line socket (127.0.0.1:19720). The add-on makes Archicad API
calls on Archicad's main thread, so no simulated mouse or keyboard input is
used and the owner can keep using the computer.

The old Win32 backend (PrintWindow, SendInput keys/clicks, toolbox template
matching) is kept as an explicit fallback with --gui. `screenshot` always uses
the Win32 PrintWindow capture because it is safe and works without focus.

Run with the `py` launcher, e.g.:
    py tools/ac20ctl.py status
    py tools/ac20ctl.py wall 0 0 4000 0
    py tools/ac20ctl.py screenshot showcase/live/ac.png
    py tools/ac20ctl.py status --gui
or through the wrapper:
    tools\\ac20ctl.cmd status
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import itertools
import json
import math
import socket
import struct
import sys
import time
from pathlib import Path

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


def _enable_dpi_awareness():
    """Match Windows physical pixels so ClientToScreen and SetCursorPos agree.

    On a mixed-DPI multi-monitor setup an unaware process scales some calls and
    not others, which makes clicks land in the wrong place. Per-monitor v2 keeps
    window rects, client→screen and cursor positioning in one coordinate space.
    """
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
        return
    except Exception:
        pass
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


_enable_dpi_awareness()

# ---------------------------------------------------------------- add-on client

ADDON_HOST = "127.0.0.1"
ADDON_PORT = 19720
ADDON_TIMEOUT = 30.0
_REQUEST_IDS = itertools.count(1)


class AddOnError(RuntimeError):
    """The add-on replied with ok=false, or the socket exchange failed."""


def _addon_params(args):
    return (
        getattr(args, "host", None) or ADDON_HOST,
        int(getattr(args, "port", None) or ADDON_PORT),
        float(getattr(args, "timeout", None) or ADDON_TIMEOUT),
    )


def addon_request(payload: dict, host: str = ADDON_HOST, port: int = ADDON_PORT,
                  timeout: float = ADDON_TIMEOUT) -> dict:
    """Send one JSON request line to the add-on and return its result object."""
    request = dict(payload)
    request.setdefault("id", next(_REQUEST_IDS))
    try:
        with socket.create_connection((host, port), timeout=timeout) as conn:
            conn.sendall((json.dumps(request, ensure_ascii=False) + "\n").encode("utf-8"))
            buffer = b""
            while b"\n" not in buffer:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                buffer += chunk
    except OSError as exc:
        raise AddOnError(
            f"cannot reach the AC20 Bridge at {host}:{port} ({exc}).\n"
            "The native add-on is not loaded. Build/install addon/AC20Bridge.apx "
            "and restart Archicad, or use --gui for the legacy Win32 backend."
        ) from exc

    line = buffer.split(b"\n", 1)[0].strip()
    if not line:
        raise AddOnError(f"the AC20 Bridge at {host}:{port} closed the connection without a reply")
    try:
        response = json.loads(line.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise AddOnError(f"invalid reply from the AC20 Bridge: {line[:200]!r}") from exc

    if not response.get("ok"):
        raise AddOnError(response.get("error", "the AC20 Bridge reported an unknown error"))
    result = response.get("result")
    if not isinstance(result, dict):
        raise AddOnError("the AC20 Bridge reply has no result object")
    return result


def _print_json(result) -> None:
    print(json.dumps(result, indent=2, ensure_ascii=False))


def _fmt_num(value, digits: int = 0) -> str:
    if isinstance(value, (int, float)):
        return f"{value:.{digits}f}"
    return "?"


# ---------------------------------------------------------------- Win32 setup

LRESULT = ctypes.c_ssize_t
WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
user32.EnumWindows.restype = wt.BOOL
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetWindow.argtypes = [wt.HWND, wt.UINT]
user32.GetWindow.restype = wt.HWND
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD
user32.GetForegroundWindow.restype = wt.HWND
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.IsIconic.argtypes = [wt.HWND]
user32.AttachThreadInput.argtypes = [wt.DWORD, wt.DWORD, wt.BOOL]
user32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_void_p
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.ScreenToClient.argtypes = [wt.HWND, ctypes.POINTER(wt.POINT)]
user32.ClientToScreen.argtypes = [wt.HWND, ctypes.POINTER(wt.POINT)]
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.GetDC.argtypes = [wt.HWND]
user32.GetDC.restype = wt.HDC
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
user32.GetWindowDC.argtypes = [wt.HWND]
user32.GetWindowDC.restype = wt.HDC
user32.PrintWindow.argtypes = [wt.HWND, wt.HDC, wt.UINT]
user32.PrintWindow.restype = wt.BOOL
user32.BringWindowToTop.argtypes = [wt.HWND]
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wt.UINT]
user32.keybd_event.argtypes = [ctypes.c_ubyte, ctypes.c_ubyte, wt.DWORD, ctypes.c_size_t]
user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]

gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.CreateCompatibleBitmap.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int]
gdi32.CreateCompatibleBitmap.restype = wt.HBITMAP
gdi32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
gdi32.SelectObject.restype = wt.HGDIOBJ
gdi32.GetDIBits.argtypes = [wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT, ctypes.c_void_p,
                            ctypes.c_void_p, wt.UINT]
gdi32.BitBlt.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                         wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD]
gdi32.BitBlt.restype = wt.BOOL
gdi32.DeleteObject.argtypes = [wt.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wt.HDC]

SW_RESTORE = 9
SW_SHOW = 5
PW_RENDERFULLCONTENT = 0x2
BI_RGB = 0
DIB_RGB_COLORS = 0
INPUT_KEYBOARD = 1
INPUT_MOUSE = 0
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_EXTENDEDKEY = 0x0001
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
GW_OWNER = 4

PROCESS_NAME = "ARCHICAD"


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
        ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", INPUTUNION)]


user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wt.UINT


# ---------------------------------------------------------------- discovery

def _proc_name(hwnd: int) -> str:
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    try:
        k32 = kernel32
        handle = k32.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
        if not handle:
            return ""
        buf = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(1024)
        k32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
        k32.CloseHandle(handle)
        return Path(buf.value).name.lower()
    except Exception:
        return ""


kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR,
                                                ctypes.POINTER(wt.DWORD)]
kernel32.CloseHandle.argtypes = [wt.HANDLE]


def find_main_window():
    """Return (hwnd, title) of the visible top-level Archicad window."""
    found = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        if user32.GetWindow(hwnd, GW_OWNER):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n == 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        title = buf.value
        if PROCESS_NAME.lower() in _proc_name(hwnd) and "ARCHICAD" in title.upper():
            r = wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            area = max(0, r.right - r.left) * max(0, r.bottom - r.top)
            found.append((area, hwnd, title, r))
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    if not found:
        return None, None
    found.sort(key=lambda x: x[0], reverse=True)
    _, hwnd, title, r = found[0]
    return hwnd, title


def require_window():
    hwnd, title = find_main_window()
    if not hwnd:
        sys.exit("Archicad 20 is not running (no ARCHICAD main window found).")
    return hwnd, title


def project_name(title: str) -> str:
    for sep in (" - GRAPHISOFT", " - Graphisoft"):
        if sep in title:
            return title.split(sep)[0].strip()
    return title.strip()


# ---------------------------------------------------------------- focus

def focus_window(hwnd) -> None:
    """Raise Archicad despite the Windows foreground lock."""
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return
    tid_cur = kernel32.GetCurrentThreadId()
    tid_fg = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    tid_tgt = user32.GetWindowThreadProcessId(hwnd, None)
    attached = []
    for tid in (tid_fg, tid_tgt):
        if tid and tid != tid_cur:
            if user32.AttachThreadInput(tid_cur, tid, True):
                attached.append(tid)
    # The classic Alt press releases the foreground lock for this thread.
    user32.keybd_event(0x12, 0, 0, 0)          # Alt down
    user32.keybd_event(0x12, 0, KEYEVENTF_KEYUP, 0)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    user32.ShowWindow(hwnd, SW_SHOW)
    for tid in attached:
        user32.AttachThreadInput(tid_cur, tid, False)
    time.sleep(0.15)


# ---------------------------------------------------------------- capture

def capture(hwnd, out_path: Path) -> Path:
    from PIL import Image

    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w = r.right - r.left
    h = r.bottom - r.top
    if w <= 0 or h <= 0:
        raise RuntimeError("Archicad window has no size")

    wdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(wdc)
    bmp = gdi32.CreateCompatibleBitmap(wdc, w, h)
    old = gdi32.SelectObject(mdc, bmp)
    ok = user32.PrintWindow(hwnd, mdc, PW_RENDERFULLCONTENT)
    if not ok:
        user32.PrintWindow(hwnd, mdc, 0)

    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h  # top-down
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = BI_RGB
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS)

    gdi32.SelectObject(mdc, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, wdc)

    img = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")

    # PrintWindow returns black for some OpenGL-heavy views. Fall back to a
    # screen grab of the window rect when the result is almost entirely black.
    if _mostly_black(img):
        img = _screen_grab(r, w, h)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def capture_screen(hwnd, out_path: Path) -> Path:
    """Grab the window rect from the screen, including popups and dialogs.

    Requires the window to be visible (usually foreground); unlike PrintWindow
    this includes menus, tooltips and modal dialogs drawn as separate windows.
    """
    from PIL import Image

    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w = r.right - r.left
    h = r.bottom - r.top
    sdc = user32.GetDC(0)
    mdc = gdi32.CreateCompatibleDC(sdc)
    bmp = gdi32.CreateCompatibleBitmap(sdc, w, h)
    old = gdi32.SelectObject(mdc, bmp)
    gdi32.BitBlt(mdc, 0, 0, w, h, sdc, r.left, r.top, 0x00CC0020)  # SRCCOPY
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = BI_RGB
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS)
    gdi32.SelectObject(mdc, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(0, sdc)
    img = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def grab_image(hwnd):
    """Return the window as a PIL RGB image via PrintWindow."""
    from PIL import Image

    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w = r.right - r.left
    h = r.bottom - r.top
    wdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(wdc)
    bmp = gdi32.CreateCompatibleBitmap(wdc, w, h)
    old = gdi32.SelectObject(mdc, bmp)
    if not user32.PrintWindow(hwnd, mdc, PW_RENDERFULLCONTENT):
        user32.PrintWindow(hwnd, mdc, 0)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = BI_RGB
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS)
    gdi32.SelectObject(mdc, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, wdc)
    return Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")


def grab_screen_image(hwnd):
    """Return the window rect grabbed from the live screen (pixel-aligned with
    real cursor positions, unlike PrintWindow on some DPI-aware windows)."""
    from PIL import Image

    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    w = r.right - r.left
    h = r.bottom - r.top
    sdc = user32.GetDC(0)
    mdc = gdi32.CreateCompatibleDC(sdc)
    bmp = gdi32.CreateCompatibleBitmap(sdc, w, h)
    old = gdi32.SelectObject(mdc, bmp)
    gdi32.BitBlt(mdc, 0, 0, w, h, sdc, r.left, r.top, 0x00CC0020)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = BI_RGB
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS)
    gdi32.SelectObject(mdc, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(0, sdc)
    return Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")


def _client_border(hwnd):
    wr = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(wr))
    p = wt.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(p))
    return p.x - wr.left, p.y - wr.top


def _mostly_black(img) -> bool:
    small = img.resize((48, 48))
    px = list(small.getdata())
    dark = sum(1 for (a, b, c) in px if a < 12 and b < 12 and c < 12)
    return dark >= len(px) * 0.97


def _screen_grab(r, w, h):
    from PIL import ImageGrab

    return ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))


# ---------------------------------------------------------------- input

def _send_inputs(inputs) -> None:
    n = len(inputs)
    arr = (INPUT * n)(*inputs)
    user32.SendInput(n, arr, ctypes.sizeof(INPUT))


def _key_input(vk: int, up: bool = False, ext: bool = False) -> INPUT:
    flags = (KEYEVENTF_KEYUP if up else 0) | (KEYEVENTF_EXTENDEDKEY if ext else 0)
    return INPUT(type=INPUT_KEYBOARD, u=INPUTUNION(ki=KEYBDINPUT(wVk=vk, wScan=0,
                                                                dwFlags=flags, time=0,
                                                                dwExtraInfo=0)))


def _char_input(ch: str, up: bool = False) -> INPUT:
    flags = KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0)
    scan = ord(ch)
    return INPUT(type=INPUT_KEYBOARD, u=INPUTUNION(ki=KEYBDINPUT(wVk=0, wScan=scan,
                                                                dwFlags=flags, time=0,
                                                                dwExtraInfo=0)))


VK = {
    "enter": 0x0D, "return": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B,
    "space": 0x20, "backspace": 0x08, "delete": 0x2E, "del": 0x2E,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73, "f5": 0x74, "f6": 0x75,
    "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
    "+": 0x6B, "-": 0x6D, "*": 0x6A, "/": 0x6F, ".": 0x6E,
}
MODS = {"ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B}
_LETTER_VK = {chr(c): c for c in range(0x41, 0x5B)}  # A-Z
_LETTER_VK.update({str(d): 0x30 + d for d in range(10)})


def send_keys(spec: str, delay: float = 0.02) -> None:
    """Type literal text, with a few escapes for special keys.

    Special keys:  \\t Tab, \\n or \\r Enter, \\e Esc (or the braced forms
    {tab} {enter} {esc} {f2} ...). A modifier chord is written in braces, e.g.
    {ctrl+s} or {ctrl+shift+s}. Everything else is typed character by
    character, so trackers accept numbers and decimals verbatim.
    """
    i = 0
    while i < len(spec):
        ch = spec[i]
        if ch == "\\" and i + 1 < len(spec):
            nxt = spec[i + 1]
            key = {"t": "tab", "n": "enter", "r": "enter", "e": "esc"}.get(nxt)
            if key:
                _tap_named(key, delay)
                i += 2
                continue
            _type_char(nxt, delay)
            i += 2
            continue
        if ch == "{":
            j = spec.find("}", i)
            if j < 0:
                raise ValueError(f"unclosed {{ in {spec!r}")
            _tap_named(spec[i + 1:j], delay)
            i = j + 1
            continue
        _type_char(ch, delay)
        i += 1


def _tap_named(name: str, delay: float) -> None:
    if "+" in name:
        parts = name.split("+")
        mods = [p.lower() for p in parts[:-1] if p.lower() in MODS]
        _chord(mods, parts[-1], delay)
        return
    key = name.lower()
    if key in MODS:
        _tap_vk(MODS[key], delay)
    elif key in VK:
        _tap_vk(VK[key], delay)
    elif len(name) == 1:
        _type_char(name, delay)
    else:
        raise ValueError(f"unknown key {{{name}}}")


_PUNCT_VK = {
    ".": 0xBE, ",": 0xBC, "-": 0xBD, "/": 0xBF, ";": 0xBA, "=": 0xBB,
    "'": 0xDE, "[": 0xDB, "]": 0xDD, "\\": 0xDC, "`": 0xC0,
}


def _type_char(ch: str, delay: float) -> None:
    # Prefer real virtual-key events: Archicad's tracker fields also use letter
    # keys (x/y/r/a ...) as shortcuts, which only fire on WM_KEYDOWN.
    if ch.upper() in _LETTER_VK and ch.isalpha():
        vk = _LETTER_VK[ch.upper()]
        _send_inputs([_key_input(vk, False), _key_input(vk, True)])
    elif ch.isdigit():
        vk = 0x30 + int(ch)
        _send_inputs([_key_input(vk, False), _key_input(vk, True)])
    elif ch in _PUNCT_VK:
        vk = _PUNCT_VK[ch]
        _send_inputs([_key_input(vk, False), _key_input(vk, True)])
    else:
        _send_inputs([_char_input(ch, False), _char_input(ch, True)])
    time.sleep(delay)


def _tap_vk(vk: int, delay: float) -> None:
    _send_inputs([_key_input(vk, False), _key_input(vk, True)])
    time.sleep(delay)


def _chord(mods, key: str, delay: float) -> None:
    vks = [MODS[m] for m in mods if m in MODS]
    for vk in vks:
        _send_inputs([_key_input(vk, False)])
    time.sleep(0.01)
    if key:
        if len(key) == 1 and key.upper() in _LETTER_VK:
            vk = _LETTER_VK[key.upper()]
            _send_inputs([_key_input(vk, False), _key_input(vk, True)])
        elif key.lower() in VK:
            vk = VK[key.lower()]
            _send_inputs([_key_input(vk, False), _key_input(vk, True)])
        else:
            _type_char(key, 0)
    time.sleep(0.01)
    for vk in reversed(vks):
        _send_inputs([_key_input(vk, True)])
    time.sleep(delay)


def set_clipboard(text: str) -> None:
    """Put text on the Windows clipboard (CF_UNICODETEXT)."""
    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002
    user32.OpenClipboard.argtypes = [wt.HWND]
    user32.OpenClipboard.restype = wt.BOOL
    user32.EmptyClipboard.restype = wt.BOOL
    user32.SetClipboardData.argtypes = [wt.UINT, wt.HANDLE]
    user32.SetClipboardData.restype = wt.HANDLE
    user32.CloseClipboard.restype = wt.BOOL
    kernel32.GlobalAlloc.argtypes = [wt.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wt.HANDLE
    kernel32.GlobalLock.argtypes = [wt.HANDLE]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wt.HANDLE]

    data = text.encode("utf-16-le") + b"\x00\x00"
    if not user32.OpenClipboard(None):
        raise RuntimeError("cannot open clipboard")
    try:
        user32.EmptyClipboard()
        h = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        ptr = kernel32.GlobalLock(h)
        ctypes.memmove(ptr, data, len(data))
        kernel32.GlobalUnlock(h)
        user32.SetClipboardData(CF_UNICODETEXT, h)
    finally:
        user32.CloseClipboard()


def move_pointer(hwnd, x: int, y: int) -> None:
    pt = wt.POINT(x, y)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    user32.SetCursorPos(pt.x, pt.y)


def click(hwnd, x: int, y: int, button: str = "left", count: int = 1) -> None:
    focus_window(hwnd)
    pt = wt.POINT(x, y)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    user32.SetCursorPos(pt.x, pt.y)
    time.sleep(0.05)
    down = MOUSEEVENTF_LEFTDOWN if button == "left" else MOUSEEVENTF_RIGHTDOWN
    up = MOUSEEVENTF_LEFTUP if button == "left" else MOUSEEVENTF_RIGHTUP
    for _ in range(count):
        _send_inputs([
            INPUT(type=INPUT_MOUSE, u=INPUTUNION(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0,
                                                               dwFlags=down, time=0,
                                                               dwExtraInfo=0))),
            INPUT(type=INPUT_MOUSE, u=INPUTUNION(mi=MOUSEINPUT(dx=0, dy=0, mouseData=0,
                                                               dwFlags=up, time=0,
                                                               dwExtraInfo=0))),
        ])
        time.sleep(0.06)


# ---------------------------------------------------------------- toolbox / tools

# Vertical distance in client pixels from the Arrow icon centre to each tool
# icon centre in the default Archicad 20 Toolbox (Arrow, Marquee, [Design]
# header, Wall, Door, Window, Column, Beam ...). Esc scrolls the Toolbox back to
# the top, so these offsets stay valid regardless of where it was scrolled.
TOOL_OFFSETS = {"arrow": 0, "marquee": 26, "wall": 77, "door": 105, "window": 132}


ICON_DIR = Path(__file__).resolve().parent / "icons"


def _icon_client_y(hwnd, name: str) -> int:
    """Locate a Toolbox icon by template matching, so layout/view shifts and
    Toolbox scrolling do not break tool selection."""
    import numpy as np
    from PIL import Image

    tpl_path = ICON_DIR / f"{name}.png"
    if not tpl_path.is_file():
        raise RuntimeError(f"missing tool icon template: {tpl_path}")
    tpl = np.asarray(Image.open(tpl_path).convert("L"), dtype=np.int16)
    tpl_mask = (tpl < 140).astype(np.int16)
    th, tw = tpl_mask.shape

    # Use a screen grab: PrintWindow on this DPI-aware window returns a bitmap
    # whose vertical layout does not line up with real cursor positions.
    img = grab_screen_image(hwnd).convert("L")
    bx, by = _client_border(hwnd)
    arr = np.asarray(img, dtype=np.int16)
    H, W = arr.shape

    best = None
    for x0 in range(4, 16, 2):
        if x0 + tw > W:
            continue
        for y0 in range(30, min(H - th, 700)):
            patch = (arr[y0:y0 + th, x0:x0 + tw] < 140)
            mismatch = int(np.count_nonzero(patch != (tpl_mask == 1)))
            if best is None or mismatch < best[0]:
                best = (mismatch, y0, x0)
    if best is None or best[0] > th * tw * 0.35:
        raise RuntimeError(f"could not find the {name} tool icon in the Toolbox")
    _, y0, _ = best
    return y0 + (th // 2) - by


def select_tool(hwnd, name: str) -> int:
    """Activate a toolbox tool. Esc first returns to Arrow and scrolls to top."""
    key = name.lower()
    if key not in TOOL_OFFSETS:
        raise SystemExit(f"unknown tool {name!r} (use arrow, wall, door, window)")

    focus_window(hwnd)
    send_keys("{esc}{esc}")
    time.sleep(0.25)
    target_y = _icon_client_y(hwnd, key)
    click(hwnd, 11, target_y)
    time.sleep(0.25)
    return target_y


# ---------------------------------------------------------------- commands

def gui_cmd_status(args) -> int:
    hwnd, title = find_main_window()
    if not hwnd:
        print("running : no")
        print("Archicad 20 is not running.")
        return 1
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    print("running : yes")
    print(f"hwnd    : {hwnd:#x}")
    print(f"title   : {title}")
    print(f"project : {project_name(title)}")
    print(f"rect    : {r.left},{r.top} {r.right - r.left}x{r.bottom - r.top}")
    print(f"focused : {'yes' if user32.GetForegroundWindow() == hwnd else 'no'}")
    print(f"minimized: {'yes' if user32.IsIconic(hwnd) else 'no'}")
    return 0


def cmd_screenshot(args) -> int:
    hwnd, _ = require_window()
    out = Path(args.out)
    if args.screen:
        focus_window(hwnd)
        capture_screen(hwnd, out)
    else:
        capture(hwnd, out)
    print(out.resolve())
    return 0


def cmd_focus(args) -> int:
    hwnd, title = require_window()
    focus_window(hwnd)
    ok = user32.GetForegroundWindow() == hwnd
    print(f"focus   : {'ok' if ok else 'blocked'} ({title})")
    return 0 if ok else 1


def cmd_keys(args) -> int:
    hwnd, _ = require_window()
    focus_window(hwnd)
    send_keys(args.text, args.delay)
    print(f"sent    : {args.text!r}")
    return 0


def cmd_tool(args) -> int:
    hwnd, _ = require_window()
    y = select_tool(hwnd, args.name)
    print(f"tool    : {args.name} (clicked y={y})")
    return 0


def _canvas_point(hwnd):
    c = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(c))
    return int(c.right * 0.45), int(c.bottom * 0.55)


def _type_coord(x: int, y: int) -> None:
    # The leading x selects the tracker's X field and starts numeric editing;
    # a bare digit alone is ignored by the tracker.
    send_keys(f"x{int(x)}\t{int(y)}\r")


def gui_cmd_wall(args) -> int:
    hwnd, _ = require_window()
    select_tool(hwnd, "wall")
    cx, cy = _canvas_point(hwnd)
    move_pointer(hwnd, cx, cy)
    time.sleep(0.3)
    x1, y1, x2, y2 = args.x1, args.y1, args.x2, args.y2
    L = int(round(math.hypot(x2 - x1, y2 - y1)))
    A = int(round(math.degrees(math.atan2(y2 - y1, x2 - x1))))
    # Tracker fields are addressed with their letter shortcuts; Enter commits a
    # field and a final Enter places the point.
    send_keys(f"x{x1}\r"); time.sleep(0.15)      # absolute X of start
    send_keys(f"y{y1}\r"); time.sleep(0.15)      # absolute Y of start
    send_keys("{enter}"); time.sleep(0.25)       # place start
    send_keys(f"r{L}\r"); time.sleep(0.15)       # length of the wall
    send_keys(f"a{A}\r"); time.sleep(0.15)       # angle
    send_keys("{enter}"); time.sleep(0.25)       # place end
    send_keys("{esc}")
    print(f"wall    : ({x1},{y1}) -> ({x2},{y2})  length={L} angle={A}")
    return 0


def gui_cmd_place_window(args) -> int:
    hwnd, _ = require_window()
    select_tool(hwnd, "window")
    time.sleep(0.2)
    click(hwnd, args.x, args.y)            # click on the wall
    time.sleep(0.35)
    click(hwnd, args.x, max(0, args.y - args.side))  # choose exterior side
    time.sleep(0.3)
    send_keys("{esc}")
    print(f"window  : placed near client ({args.x},{args.y})")
    print("          current Window tool part is used; set AU Multi Window first")
    return 0


def cmd_status(args) -> int:
    if getattr(args, "gui", False):
        return gui_cmd_status(args)
    result = addon_request({"cmd": "status"}, *_addon_params(args))
    if getattr(args, "json", False):
        _print_json(result)
        return 0
    addon = f"{result.get('addon', 'AC20 Bridge')} {result.get('addonVersion', '')}".strip()
    print(f"addon    : alive  {addon}")
    print(f"archicad : {result.get('archicadVersion', '?')}.{result.get('release', '?')} "
          f"(build {result.get('build', '?')})")
    print(f"project  : {result.get('project') or '(untitled)'}")
    print(f"title    : {result.get('title', '')}")
    print(f"endpoint : {result.get('endpoint', '')}")
    print(f"main-thread API calls: {'yes' if result.get('mainThread') else 'no'}")
    return 0


def cmd_wall(args) -> int:
    if args.gui:
        return gui_cmd_wall(args)
    payload = {"cmd": "wall", "x1": args.x1, "y1": args.y1, "x2": args.x2, "y2": args.y2}
    if args.height is not None:
        payload["height"] = args.height
    if args.thickness is not None:
        payload["thickness"] = args.thickness
    result = addon_request(payload, *_addon_params(args))
    if args.json:
        _print_json(result)
        return 0
    print(f"wall    : {result.get('guid', '?')}  "
          f"({args.x1},{args.y1}) -> ({args.x2},{args.y2}) mm  "
          f"length={_fmt_num(result.get('length'))}")
    return 0


def _list_details(item: dict) -> str:
    kind = item.get("type")
    if kind == "wall":
        return (f"({_fmt_num(item.get('x1'))},{_fmt_num(item.get('y1'))}) -> "
                f"({_fmt_num(item.get('x2'))},{_fmt_num(item.get('y2'))})  "
                f"L={_fmt_num(item.get('length'))} H={_fmt_num(item.get('height'))} "
                f"T={_fmt_num(item.get('thickness'))}")
    if kind in ("window", "door"):
        return (f"wall={item.get('owner', '?')} offset={_fmt_num(item.get('offset'))} "
                f"{_fmt_num(item.get('width'))}x{_fmt_num(item.get('height'))} "
                f"{item.get('libraryPart', '')}").strip()
    return f"floor={item.get('floor', '?')} layer={item.get('layer', '?')}"


def cmd_list(args) -> int:
    result = addon_request({"cmd": "list", "type": args.type}, *_addon_params(args))
    if args.json:
        _print_json(result)
        return 0
    items = result.get("items") or []
    print(f"list    : {result.get('type', 'all')}  count={result.get('count', len(items))}")
    print(f"{'type':8} {'guid':36} details")
    for item in items:
        if not isinstance(item, dict):
            continue
        print(f"{str(item.get('type', '?')):8} {str(item.get('guid', '')):36} {_list_details(item)}")
    return 0


def cmd_place_window(args) -> int:
    values = list(args.args)
    if args.gui:
        if len(values) != 2:
            raise SystemExit("place-window --gui needs: place-window <x> <y> --gui")
        try:
            x, y = int(values[0]), int(values[1])
        except ValueError:
            raise SystemExit("place-window --gui needs integer client coordinates")
        return gui_cmd_place_window(argparse.Namespace(x=x, y=y, side=args.side))

    if len(values) != 2:
        raise SystemExit(
            'place-window needs: place-window <wallGuid> <offset_mm> [--name "AU Multi Window"]')
    wall_guid, offset_text = values
    try:
        offset = int(offset_text)
    except ValueError:
        raise SystemExit("place-window offset must be an integer number of millimetres")

    payload = {"cmd": "place-window", "wall": wall_guid, "offset": offset, "name": args.name}
    result = addon_request(payload, *_addon_params(args))
    if args.json:
        _print_json(result)
        return 0
    print(f"window  : {result.get('guid', '?')}  on {result.get('wall', '?')} "
          f"at {_fmt_num(result.get('offset'))} mm "
          f"({result.get('libraryPart', '')} "
          f"{_fmt_num(result.get('width'))}x{_fmt_num(result.get('height'))})")
    return 0


def cmd_set_param(args) -> int:
    payload = {"cmd": "set-param", "guid": args.guid, "name": args.name, "value": args.value}
    result = addon_request(payload, *_addon_params(args))
    if args.json:
        _print_json(result)
        return 0
    print(f"param   : {result.get('guid', '?')} {result.get('name', '?')} = "
          f"{result.get('value', '?')} "
          f"({result.get('element', '?')}, param type {result.get('paramType', '?')})")
    return 0


def cmd_view(args) -> int:
    hwnd, _ = require_window()
    focus_window(hwnd)
    kind = args.kind.lower()
    if kind == "plan":
        send_keys("{f2}")
    elif kind == "3d":
        send_keys("{f3}")
    elif kind in ("axo", "axonometry"):
        send_keys("{ctrl+f3}")
    elif kind == "perspective":
        send_keys("{shift+f3}")
    elif kind == "elevation":
        send_keys("{f2}")
        time.sleep(0.3)
        click(hwnd, args.tab_x, args.tab_y)
    else:
        raise SystemExit("view: use plan, 3d, axo, perspective or elevation")
    time.sleep(0.4)
    print(f"view    : {kind}")
    return 0


def cmd_move(args) -> int:
    hwnd, _ = require_window()
    focus_window(hwnd)
    pt = wt.POINT(args.x, args.y)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    user32.SetCursorPos(pt.x, pt.y)
    print(f"moved   : {args.x},{args.y}")
    return 0


def cmd_click(args) -> int:
    hwnd, _ = require_window()
    click(hwnd, args.x, args.y, args.button, args.count)
    print(f"clicked : {args.x},{args.y} {args.button} x{args.count}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ac20ctl", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", default=None, help="add-on host (default 127.0.0.1)")
    p.add_argument("--port", type=int, default=None, help="add-on port (default 19720)")
    p.add_argument("--timeout", type=float, default=None, help="socket timeout in seconds")
    sub = p.add_subparsers(dest="command", required=True)

    # Same options after the subcommand, without overwriting global values when
    # they are absent. This lets both `ac20ctl --port N status` and
    # `ac20ctl status --port N` work.
    addon_opts = argparse.ArgumentParser(add_help=False)
    addon_opts.add_argument("--host", default=argparse.SUPPRESS)
    addon_opts.add_argument("--port", type=int, default=argparse.SUPPRESS)
    addon_opts.add_argument("--timeout", type=float, default=argparse.SUPPRESS)

    st = sub.add_parser("status", parents=[addon_opts],
                        help="add-on status (use --gui for the old window status)")
    st.add_argument("--gui", action="store_true", help="legacy Win32 window status")
    st.add_argument("--json", action="store_true", help="print the raw JSON result")

    s = sub.add_parser("screenshot", help="capture the Archicad window to a PNG (PrintWindow)")
    s.add_argument("out")
    s.add_argument("--screen", action="store_true",
                   help="screen grab (includes menus/dialogs; needs foreground)")

    sub.add_parser("focus", help="legacy GUI: bring the Archicad window to the foreground")

    k = sub.add_parser("keys", help="legacy GUI: send a key spec to Archicad")
    k.add_argument("text")
    k.add_argument("--delay", type=float, default=0.02)

    t = sub.add_parser("tool", help="legacy GUI: activate a toolbox tool")
    t.add_argument("name", help="arrow, wall, door or window")

    w = sub.add_parser("wall", parents=[addon_opts],
                       help="create a wall from model coordinates in mm")
    w.add_argument("x1", type=int)
    w.add_argument("y1", type=int)
    w.add_argument("x2", type=int)
    w.add_argument("y2", type=int)
    w.add_argument("--height", type=int, default=None, help="wall height in mm (add-on only)")
    w.add_argument("--thickness", type=int, default=None, help="wall thickness in mm (add-on only)")
    w.add_argument("--gui", action="store_true", help="legacy Win32 tracker backend")
    w.add_argument("--json", action="store_true", help="print the raw JSON result")

    l = sub.add_parser("list", parents=[addon_opts],
                       help="list elements and basic geometry (add-on only)")
    l.add_argument("type", nargs="?", default="all",
                   help="wall, window, door, object, slab, roof, column, beam, zone, mesh, all")
    l.add_argument("--json", action="store_true", help="print the raw JSON result")

    pw = sub.add_parser("place-window", parents=[addon_opts],
                        help="place a window part on a wall (or legacy x y with --gui)")
    pw.add_argument("args", nargs="+",
                    help="wallGuid offset_mm (add-on), or x y (--gui)")
    pw.add_argument("--name", default="AU Multi Window", help="library part name")
    pw.add_argument("--side", type=int, default=22,
                    help="--gui only: pixels toward the exterior for the orientation click")
    pw.add_argument("--gui", action="store_true", help="legacy Win32 placement")
    pw.add_argument("--json", action="store_true", help="print the raw JSON result")

    sp = sub.add_parser("set-param", parents=[addon_opts],
                        help="set a GDL parameter of a placed library-part element")
    sp.add_argument("guid")
    sp.add_argument("name")
    sp.add_argument("value")
    sp.add_argument("--json", action="store_true", help="print the raw JSON result")

    v = sub.add_parser("view", help="legacy GUI: switch view (plan, 3d, axo, perspective, elevation)")
    v.add_argument("kind")
    v.add_argument("--tab-x", type=int, default=760)
    v.add_argument("--tab-y", type=int, default=104)

    m = sub.add_parser("move", help="legacy GUI: move the pointer to client coordinates")
    m.add_argument("x", type=int)
    m.add_argument("y", type=int)

    c = sub.add_parser("click", help="legacy GUI: click in Archicad client coordinates")
    c.add_argument("x", type=int)
    c.add_argument("y", type=int)
    c.add_argument("--button", choices=["left", "right"], default="left")
    c.add_argument("--count", type=int, default=1)

    args = p.parse_args(argv)
    handlers = {
        "status": cmd_status, "screenshot": cmd_screenshot, "focus": cmd_focus,
        "keys": cmd_keys, "move": cmd_move, "click": cmd_click,
        "tool": cmd_tool, "wall": cmd_wall, "list": cmd_list,
        "place-window": cmd_place_window, "set-param": cmd_set_param,
        "view": cmd_view,
    }
    try:
        return handlers[args.command](args)
    except AddOnError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
