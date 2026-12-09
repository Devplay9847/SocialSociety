"""Stream Society Windows Ghost Mini-Player application."""

from __future__ import annotations

import ctypes
import json
import os
import re
import subprocess
import sys
import threading
import time
from typing import Any, Callable
import urllib.parse
import urllib.request

import clr

clr.AddReference("System")
from System import Action  # type: ignore  # noqa: E402
import webview  # noqa: E402

from badge_widget import CornerBadge  # noqa: E402
from bridge_server import BRIDGE_HOST, BRIDGE_PORT, BridgeServer  # noqa: E402
from player_assets import build_youtube_inject_js  # noqa: E402
from tray_manager import TrayManager  # noqa: E402
from win32_utils import (  # noqa: E402
    MOD_ALT,
    MOD_CONTROL,
    MOD_SHIFT,
    VK_D,
    VK_H,
    VK_M,
    VK_OEM_3,
    VK_OEM_4,
    VK_OEM_6,
    VK_OEM_MINUS,
    VK_P,
    VK_R,
    VK_SPACE,
    VK_X,
    VK_Y,
    GlobalHotkeyManager,
    apply_stealth_ex_styles,
    fast_show_hide,
    get_cursor_pos,
    get_screen_size,
    get_window_rect_physical,
    get_work_area,
    is_cursor_inside_window,
    is_left_mouse_down,
    set_window_rect_physical,
    start_native_drag,
)

if getattr(sys, "frozen", False):
    RESOURCE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    local_app = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    legacy_dir = os.path.join(local_app, "StealthTube")
    DATA_DIR = os.path.join(local_app, "StreamSociety")
    if not os.path.exists(DATA_DIR) and os.path.isdir(legacy_dir):
        try:
            os.rename(legacy_dir, DATA_DIR)
        except Exception:
            DATA_DIR = legacy_dir
else:
    RESOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = RESOURCE_DIR

os.makedirs(DATA_DIR, exist_ok=True)
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
PROFILE_DIR = os.path.join(DATA_DIR, "profile")
ICON_PATH = os.path.join(RESOURCE_DIR, "app_logo.ico")
PNG_ICON_PATH = os.path.join(RESOURCE_DIR, "app_logo.png")

APP_NAME = "Stream Society"
APP_VERSION = "1.0.3"
AUTHOR_NAME = "Devendra Kumar"
SUPPORT_URL = "https://buymeacoffee.com/devendranic"

SIZE_PRESETS: dict[str, tuple[int, int]] = {
    "micro": (192, 108),
    "mini": (280, 158),
    "compact": (384, 216),
    "medium": (480, 270),
    "browse": (760, 520),
}

DEFAULT_CONFIG: dict[str, Any] = {
    "opacity": 0.78,
    "dim_opacity": 0.22,
    "click_through": False,
    "auto_dim": False,
    "view_mode": "browse",
    "calm_theme": False,
    "large_captions": False,
    "pin_bar": False,
    "theme": "glass-dark",
    "hot_corner": "top_left",
    "preset": "mini",
    "corner": "bottom_right",
    "badge_edge": "bottom_right",
    "badge_y_ratio": 0.82,
    "last_open_rect": None,
}


def extract_youtube_video_id(raw_url: str) -> tuple[str | None, int]:
    """Parse YouTube watch/shorts/live/youtu.be URLs or raw 11-char IDs."""
    text = (raw_url or "").strip()
    if not text:
        return None, 0
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", text):
        return text, 0

    try:
        parsed = urllib.parse.urlparse(text)
    except Exception:
        return None, 0

    host = parsed.netloc.lower()
    if "youtube.com" not in host and "youtu.be" not in host:
        return None, 0

    qs = urllib.parse.parse_qs(parsed.query)
    video_id = qs.get("v", [None])[0]
    if not video_id and parsed.path.startswith("/shorts/"):
        parts = parsed.path.split("/")
        video_id = parts[2] if len(parts) > 2 else None
    elif not video_id and parsed.path.startswith("/live/"):
        parts = parsed.path.split("/")
        video_id = parts[2] if len(parts) > 2 else None
    elif not video_id and "youtu.be" in host:
        video_id = parsed.path.lstrip("/").split("/")[0] or None

    start_sec = 0
    t_raw = qs.get("t", ["0"])[0]
    match = re.match(r"^(\d+)", str(t_raw))
    if match:
        start_sec = int(match.group(1))

    return video_id, start_sec


class JSBridgeAPI:
    """Exposed to window.pywebview.api inside Standby and injected YouTube pages."""

    def __init__(self, app: StealthTubeApp) -> None:
        self._app = app

    def start_drag(self) -> None:
        self._app.start_drag()

    def resize_delta(self, dx: int, dy: int) -> None:
        self._app.resize_edge("se", int(dx), int(dy))

    def resize_edge(self, edge: str, dx: int, dy: int) -> None:
        self._app.resize_edge(str(edge), int(dx), int(dy))

    def start_edge_resize(self, edge: str) -> None:
        self._app.start_edge_resize(str(edge))

    def apply_size_preset(self, preset_name: str) -> None:
        self._app.apply_size_preset(str(preset_name))

    def snap_corner(self, corner: str) -> None:
        self._app.snap_corner(str(corner))

    def toggle_hide(self) -> None:
        self._app.toggle_hide()

    def minimize_to_badge(self) -> None:
        self._app.minimize_to_badge()

    def toggle_minimize_badge(self) -> None:
        self._app.toggle_minimize_badge()

    def restore_last_size(self) -> None:
        self._app.restore_last_size()

    def toggle_click_through(self) -> None:
        self._app.toggle_click_through()

    def toggle_auto_dim(self) -> None:
        self._app.toggle_auto_dim()

    def toggle_camouflage(self) -> None:
        self._app.toggle_camouflage()

    def toggle_browse_mode(self) -> None:
        self._app.toggle_browse_mode()

    def set_view_mode(self, mode: str) -> None:
        self._app.set_view_mode(str(mode))

    def toggle_calm_theme(self) -> None:
        self._app.toggle_calm_theme()

    def toggle_large_captions(self) -> None:
        self._app.toggle_large_captions()

    def toggle_pin_bar(self) -> None:
        self._app.toggle_pin_bar()

    def set_theme(self, theme: str) -> None:
        self._app.set_theme(str(theme))

    def set_hot_corner(self, corner: str) -> None:
        self._app.set_hot_corner(str(corner))

    def set_opacity(self, value: float) -> None:
        self._app.set_opacity(float(value))

    def set_dim_opacity(self, value: float) -> None:
        self._app.set_dim_opacity(float(value))

    def step_opacity(self, delta: float) -> None:
        self._app.set_opacity(self._app.opacity + float(delta))

    def load_youtube_url(self, url: str) -> bool:
        ok, _ = self._app.play_from_bridge({"url": url, "show": True})
        return ok

    def open_youtube_home(self) -> None:
        self._app.open_youtube_home()

    def search_youtube(self, query: str) -> None:
        self._app.search_youtube(str(query))

    def show_standby(self) -> None:
        self._app.show_standby()

    def open_support_url(self) -> None:
        self._app.open_support_url()

    def quit_app(self) -> None:
        self._app.quit_app()

    def notify_injected(self) -> None:
        self._app.mark_injected()


class StealthTubeApp:
    """Coordinates WebView2 player window, corner badge, Win32 styles, hotkeys, bridge, and tray."""

    def __init__(self) -> None:
        cfg = self._load_config()
        self.opacity: float = float(cfg.get("opacity", 0.85))
        self.dim_opacity: float = float(cfg.get("dim_opacity", 0.22))
        self.click_through: bool = False
        self.auto_dim: bool = bool(cfg.get("auto_dim", False))

        # First screen always opens on YouTube Home in full functional Browse mode
        self.view_mode: str = "browse"
        self.calm_theme: bool = bool(cfg.get("calm_theme", False))
        self.large_captions: bool = bool(cfg.get("large_captions", False))
        self.pin_bar: bool = bool(cfg.get("pin_bar", False))
        self.theme: str = str(cfg.get("theme", "glass-dark"))
        self.hot_corner: str = str(cfg.get("hot_corner", "top_left"))
        self.corner: str = str(cfg.get("corner", "bottom_right"))
        self.preset: str = str(cfg.get("preset", "mini"))
        self.badge_edge: str = str(cfg.get("badge_edge", "bottom_right"))
        self.badge_y_ratio: float = float(cfg.get("badge_y_ratio", 0.82))

        saved_rect = cfg.get("last_open_rect")
        self.last_open_rect: list[int] | None = (
            list(saved_rect) if isinstance(saved_rect, list) and len(saved_rect) == 4 else None
        )
        self.previous_rect: list[int] | None = self.last_open_rect

        self.visible: bool = True
        self.minimized_to_badge: bool = False
        self.paused: bool = False
        self.player_injected: bool = False
        self.current_video_id: str | None = None
        self.current_url: str = "https://www.youtube.com/"
        self.pending_seek_seconds: int = 0

        self._cursor_hovering: bool = True
        self._current_alpha: float = self.opacity
        self._last_applied_click_through: bool | None = None
        self._save_timer: threading.Timer | None = None
        self._sync_timer: threading.Timer | None = None
        self._tray_timer: threading.Timer | None = None
        self._io_lock = threading.Lock()
        self._resizing_active = False
        self._allow_close: bool = False
        self._stop_event = threading.Event()
        self._state_lock = threading.Lock()
        self._window: webview.Window | None = None

        self._badge = CornerBadge(self)
        self._bridge = BridgeServer(self)
        self._tray = TrayManager(self, PNG_ICON_PATH if os.path.isfile(PNG_ICON_PATH) else ICON_PATH)
        self._hotkeys = GlobalHotkeyManager()
        self._register_global_hotkeys()

    @property
    def camouflage(self) -> bool:
        return self.view_mode == "camouflage"

    @property
    def browse_mode(self) -> bool:
        return self.view_mode == "browse"

    def _load_config(self) -> dict[str, Any]:
        if os.path.isfile(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return {**DEFAULT_CONFIG, **data}
            except Exception:
                pass
        return dict(DEFAULT_CONFIG)

    def _save_config(self, immediate: bool = False) -> None:
        if not immediate:
            if self._save_timer is not None:
                self._save_timer.cancel()
            self._save_timer = threading.Timer(0.5, lambda: self._save_config(immediate=True))
            self._save_timer.daemon = True
            self._save_timer.start()
            return
        if self._save_timer is not None:
            self._save_timer.cancel()
            self._save_timer = None
        data = {
            "opacity": round(self.opacity, 2),
            "dim_opacity": round(self.dim_opacity, 2),
            "click_through": self.click_through,
            "auto_dim": self.auto_dim,
            "view_mode": self.view_mode,
            "calm_theme": self.calm_theme,
            "large_captions": self.large_captions,
            "pin_bar": self.pin_bar,
            "theme": self.theme,
            "hot_corner": self.hot_corner,
            "preset": self.preset,
            "corner": self.corner,
            "badge_edge": self.badge_edge,
            "badge_y_ratio": round(self.badge_y_ratio, 3),
            "last_open_rect": self.last_open_rect,
        }
        tmp_path = CONFIG_PATH + ".tmp"
        with self._io_lock:
            try:
                with open(tmp_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                os.replace(tmp_path, CONFIG_PATH)
            except Exception:
                pass

    def _register_global_hotkeys(self) -> None:
        # Priority #1: global Minimize <-> Restore from any app
        self._hotkeys.register(MOD_CONTROL | MOD_SHIFT, VK_SPACE, self.toggle_minimize_badge)
        self._hotkeys.register(MOD_ALT, VK_OEM_3, self.toggle_minimize_badge)

        mods = MOD_CONTROL | MOD_ALT
        self._hotkeys.register(mods, VK_H, self.toggle_hide)
        self._hotkeys.register(mods, VK_OEM_MINUS, self.toggle_minimize_badge)
        self._hotkeys.register(mods, VK_R, self.restore_last_size)
        self._hotkeys.register(mods, VK_Y, self.toggle_browse_mode)
        self._hotkeys.register(mods, VK_X, self.toggle_click_through)
        self._hotkeys.register(mods, VK_M, self.toggle_camouflage)
        self._hotkeys.register(mods, VK_D, self.toggle_auto_dim)
        self._hotkeys.register(mods, VK_P, self.toggle_play_pause)
        self._hotkeys.register(mods, VK_OEM_4, lambda: self.set_opacity(self.opacity - 0.10))
        self._hotkeys.register(mods, VK_OEM_6, lambda: self.set_opacity(self.opacity + 0.10))

    def _get_form(self) -> Any:
        return getattr(self._window, "native", None) if self._window else None

    def _get_hwnd(self) -> int:
        form = self._get_form()
        if form is None:
            return 0
        try:
            return int(form.Handle.ToInt32())
        except Exception:
            return 0

    def _run_on_ui(self, fn: Callable[[], None]) -> None:
        form = self._get_form()
        if form is None:
            return
        try:
            if form.InvokeRequired:
                form.BeginInvoke(Action(fn))
            else:
                fn()
        except Exception:
            pass

    def _capture_current_rect(self, save_as_previous: bool = False) -> list[int] | None:
        hwnd = self._get_hwnd()
        if not hwnd or not self.visible:
            return None
        rect = get_window_rect_physical(hwnd)
        if not rect:
            return None
        rect_list = [rect[0], rect[1], rect[2], rect[3]]
        if save_as_previous:
            self.previous_rect = rect_list
        self.last_open_rect = rect_list
        return rect_list

    def _apply_rect_clamped_ui(self, rect: list[int]) -> None:
        hwnd = self._get_hwnd()
        if not hwnd:
            return
        left, top, right, bottom = get_work_area()
        x, y, w, h = rect
        w = max(200, min(w, right - left - 16))
        h = max(120, min(h, bottom - top - 16))
        x = max(left, min(x, right - w))
        y = max(top, min(y, bottom - h))
        set_window_rect_physical(hwnd, x, y, w, h)

    def _apply_visual_state_ui(self, force_styles: bool = False) -> None:
        form = self._get_form()
        if form is None:
            return

        alpha = self._current_alpha if self.auto_dim else self.opacity
        max_alpha = 0.99 if self.click_through else 1.0
        alpha = max(0.10, min(max_alpha, alpha))

        try:
            form.Opacity = alpha
            if force_styles or self._last_applied_click_through != self.click_through:
                form.TopMost = True
                hwnd = int(form.Handle.ToInt32())
                apply_stealth_ex_styles(hwnd, click_through=self.click_through, hide_from_alt_tab=True)
                self._last_applied_click_through = self.click_through
        except Exception:
            pass

    def _on_shown(self) -> None:
        def _init_ui() -> None:
            self._apply_visual_state_ui()
            if self.last_open_rect and self.last_open_rect[2] >= 360:
                self._apply_rect_clamped_ui(self.last_open_rect)
            else:
                self._resize_and_snap_ui(*SIZE_PRESETS["browse"], self.corner)
                self._capture_current_rect()
            self._badge.warm_up()

        self._run_on_ui(_init_ui)

    def _tray_refresh_async(self) -> None:
        if self._tray_timer is not None:
            self._tray_timer.cancel()
        self._tray_timer = threading.Timer(0.25, self._tray.refresh)
        self._tray_timer.daemon = True
        self._tray_timer.start()

    def _js_state_payload(self) -> dict[str, Any]:
        return {
            "app_version": APP_VERSION,
            "view_mode": self.view_mode,
            "opacity": round(self.opacity, 2),
            "dim_opacity": round(self.dim_opacity, 2),
            "click_through": self.click_through,
            "auto_dim": self.auto_dim,
            "calm_theme": self.calm_theme,
            "large_captions": self.large_captions,
            "pin_bar": self.pin_bar,
            "theme": self.theme,
            "hot_corner": self.hot_corner,
            "corner": self.corner,
        }

    def _sync_js_state(self, immediate: bool = False) -> None:
        if not immediate:
            if self._sync_timer is not None:
                self._sync_timer.cancel()
            self._sync_timer = threading.Timer(0.10, lambda: self._sync_js_state(immediate=True))
            self._sync_timer.daemon = True
            self._sync_timer.start()
            return
        payload = json.dumps(self._js_state_payload())
        self._eval_video_js(f"if (window.__stealthSyncState) window.__stealthSyncState({payload});")

    def _on_loaded(self) -> None:
        if not self._window:
            return
        url = self._window.get_current_url() or ""
        if "youtube.com" in url:
            with self._state_lock:
                self.current_url = url
                vid, _ = extract_youtube_video_id(url)
                if vid:
                    self.current_video_id = vid
            js = build_youtube_inject_js(self.pending_seek_seconds, self._js_state_payload())
            self.pending_seek_seconds = 0
            self._eval_video_js(js)

    def _on_closing(self) -> bool | None:
        if self._allow_close:
            return None
        self.minimize_to_badge()
        return False

    def _is_in_hot_corner(self, x: int, y: int) -> bool:
        hc = self.hot_corner
        if hc == "off":
            return False
        sw, sh = get_screen_size()
        t = 6
        if hc == "top_left":
            return x <= t and y <= t
        if hc == "top_right":
            return x >= (sw - 1 - t) and y <= t
        if hc == "bottom_left":
            return x <= t and y >= (sh - 1 - t)
        if hc == "bottom_right":
            return x >= (sw - 1 - t) and y >= (sh - 1 - t)
        return False

    def _auto_dim_loop(self) -> None:
        was_in_corner = False
        last_corner_trigger = 0.0
        while not self._stop_event.is_set():
            if self.hot_corner != "off":
                pt = get_cursor_pos()
                if pt:
                    in_corner = self._is_in_hot_corner(pt[0], pt[1])
                    now = time.monotonic()
                    if in_corner and not was_in_corner and (now - last_corner_trigger) >= 0.70:
                        last_corner_trigger = now
                        self.toggle_minimize_badge()
                    was_in_corner = in_corner

            if self.visible and self.auto_dim:
                hwnd = self._get_hwnd()
                if hwnd:
                    hovering = is_cursor_inside_window(hwnd, padding=10)
                    self._cursor_hovering = hovering
                    target = self.opacity if hovering else min(self.opacity, self.dim_opacity)
                    diff = target - self._current_alpha
                    if abs(diff) > 0.02:
                        step = max(-0.12, min(0.12, diff))
                        self._current_alpha += step
                        if abs(target - self._current_alpha) <= 0.025:
                            self._current_alpha = target
                        self._run_on_ui(self._apply_visual_state_ui)
                        time.sleep(0.04)
                        continue
            else:
                self._cursor_hovering = True
                self._current_alpha = self.opacity
            time.sleep(0.05 if self.hot_corner != "off" else 0.16)

    def get_status(self) -> dict[str, Any]:
        live_url = None
        if self._window:
            try:
                live_url = self._window.get_current_url()
            except Exception:
                live_url = None
        with self._state_lock:
            if live_url and "youtube.com" in live_url:
                self.current_url = live_url
                vid, _ = extract_youtube_video_id(live_url)
                self.current_video_id = vid
            return {
                "running": True,
                "visible": self.visible,
                "minimized_to_badge": self.minimized_to_badge,
                "opacity": round(self.opacity, 2),
                "dim_opacity": round(self.dim_opacity, 2),
                "click_through": self.click_through,
                "auto_dim": self.auto_dim,
                "mode": self.view_mode,
                "view_mode": self.view_mode,
                "calm_theme": self.calm_theme,
                "large_captions": self.large_captions,
                "pin_bar": self.pin_bar,
                "theme": self.theme,
                "hot_corner": self.hot_corner,
                "preset": self.preset,
                "corner": self.corner,
                "badge_edge": self.badge_edge,
                "video_id": self.current_video_id,
                "current_url": self.current_url,
                "paused": self.paused,
                "player_injected": self.player_injected,
                "version": APP_VERSION,
                "pid": os.getpid(),
                "exe_path": os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__),
            }

    def mark_injected(self) -> None:
        with self._state_lock:
            self.player_injected = True

    def update_badge_position(self, edge: str, y_ratio: float) -> None:
        with self._state_lock:
            self.badge_edge = edge
            self.badge_y_ratio = y_ratio
        self._save_config()

    def play_from_bridge(self, payload: dict[str, Any]) -> tuple[bool, str]:
        raw_url = str(payload.get("url") or "")
        explicit_id = str(payload.get("videoId") or "").strip()
        video_id, parsed_time = extract_youtube_video_id(raw_url or explicit_id)
        if not video_id and explicit_id:
            video_id = explicit_id

        if video_id:
            start_time = int(payload.get("time") or parsed_time or 0)
            target_url = f"https://www.youtube.com/watch?v={video_id}"
            if start_time > 0:
                target_url += f"&t={start_time}s"
            msg = f"Playing {video_id}"
        elif "youtube.com" in raw_url:
            start_time = 0
            target_url = raw_url
            msg = "Opening YouTube"
        else:
            return False, "Invalid YouTube URL or video ID"

        # Save previous size before switching into mini player from Chrome handoff
        self._capture_current_rect(save_as_previous=True)

        with self._state_lock:
            self.current_video_id = video_id
            self.current_url = target_url
            self.pending_seek_seconds = start_time
            self.paused = False
            self.player_injected = False
            if video_id:
                self.view_mode = "video"

        if payload.get("show", True):
            if self.minimized_to_badge:
                self.restore_from_badge(restore_rect=False)
            else:
                self.set_visible(True)

        if self.view_mode == "browse":
            self.apply_size_preset("browse")
        else:
            preset_key = self.preset if self.preset in SIZE_PRESETS and self.preset != "browse" else "mini"
            self.apply_size_preset(preset_key)

        if self._window:
            self._window.load_url(target_url)
        self._tray.refresh()
        return True, msg

    def open_youtube_home(self) -> None:
        home_url = "https://www.youtube.com/"
        with self._state_lock:
            self.current_video_id = None
            self.current_url = home_url
            self.player_injected = False
        self.set_view_mode("browse", navigate_if_standby=False)
        if self.minimized_to_badge:
            self.restore_from_badge()
        else:
            self.set_visible(True)
        if self._window:
            self._window.load_url(home_url)
        self._tray.refresh()

    def search_youtube(self, query: str) -> None:
        q = (query or "").strip()
        if not q:
            self.open_youtube_home()
            return
        search_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(q)}"
        with self._state_lock:
            self.current_video_id = None
            self.current_url = search_url
            self.player_injected = False
        self.set_view_mode("browse", navigate_if_standby=False)
        if self.minimized_to_badge:
            self.restore_from_badge()
        else:
            self.set_visible(True)
        if self._window:
            self._window.load_url(search_url)
        self._tray.refresh()

    def show_standby(self) -> None:
        standby_url = f"http://{BRIDGE_HOST}:{BRIDGE_PORT}/standby"
        with self._state_lock:
            self.current_video_id = None
            self.current_url = standby_url
            self.player_injected = False
        if self.minimized_to_badge:
            self.restore_from_badge(restore_rect=False)
        else:
            self.set_visible(True)
        self._run_on_ui(lambda: self._resize_and_snap_ui(380, 270, self.corner))
        if self._window:
            self._window.load_url(standby_url)
        self._tray.refresh()

    def handle_control(self, payload: dict[str, Any]) -> None:
        action = str(payload.get("action") or "")
        value = payload.get("value")
        if action == "toggle_hide":
            self.toggle_hide()
        elif action == "minimize_badge":
            self.minimize_to_badge()
        elif action == "restore_badge":
            self.restore_from_badge()
        elif action == "toggle_minimize_badge":
            self.toggle_minimize_badge()
        elif action == "restore_last_size":
            self.restore_last_size()
        elif action == "show":
            if self.minimized_to_badge:
                self.restore_from_badge()
            else:
                self.set_visible(True)
        elif action == "hide":
            self.set_visible(False)
        elif action == "toggle_click_through":
            self.toggle_click_through()
        elif action == "toggle_auto_dim":
            self.toggle_auto_dim()
        elif action == "toggle_camouflage":
            self.toggle_camouflage()
        elif action == "toggle_browse":
            self.toggle_browse_mode()
        elif action == "set_view_mode" and value:
            self.set_view_mode(str(value))
        elif action == "open_home":
            self.open_youtube_home()
        elif action == "search" and value:
            self.search_youtube(str(value))
        elif action == "toggle_calm_theme":
            self.toggle_calm_theme()
        elif action == "toggle_large_captions":
            self.toggle_large_captions()
        elif action == "toggle_pin_bar":
            self.toggle_pin_bar()
        elif action == "set_theme" and value:
            self.set_theme(str(value))
        elif action == "set_hot_corner" and value:
            self.set_hot_corner(str(value))
        elif action == "open_support":
            self.open_support_url()
        elif action == "toggle_pause":
            self.toggle_play_pause()
        elif action == "set_opacity" and value is not None:
            self.set_opacity(float(value))
        elif action == "set_dim_opacity" and value is not None:
            self.set_dim_opacity(float(value))
        elif action == "set_preset" and value:
            self.apply_size_preset(str(value))
        elif action == "snap_corner" and value:
            self.snap_corner(str(value))
        elif action == "quit":
            self.quit_app()

    def minimize_to_badge(self) -> None:
        hwnd = self._get_hwnd()
        badge_hwnd = self._badge.hwnd
        self._capture_current_rect(save_as_previous=True)
        with self._state_lock:
            self.minimized_to_badge = True
            self.visible = False

        # Instant (<1ms) Win32 hide/show before WinForms/disk/tray bookkeeping
        fast_show_hide(hwnd, False)
        if badge_hwnd:
            fast_show_hide(badge_hwnd, True)

        def _min_ui() -> None:
            form = self._get_form()
            if form is not None:
                form.Hide()
            self._badge.show_ui()

        self._run_on_ui(_min_ui)
        self._save_config()
        self._tray_refresh_async()

    def restore_from_badge(self, restore_rect: bool = True) -> None:
        hwnd = self._get_hwnd()
        badge_hwnd = self._badge.hwnd
        with self._state_lock:
            self.minimized_to_badge = False
            self.visible = True
            target_rect = list(self.last_open_rect) if (restore_rect and self.last_open_rect) else None

        # Instant (<1ms) Win32 restore before WinForms/tray bookkeeping
        if badge_hwnd:
            fast_show_hide(badge_hwnd, False)
        fast_show_hide(hwnd, True)

        def _rest_ui() -> None:
            self._badge.hide_ui()
            form = self._get_form()
            if form is None:
                return
            if target_rect:
                self._apply_rect_clamped_ui(target_rect)
            form.Show()
            self._apply_visual_state_ui()

        self._run_on_ui(_rest_ui)
        self._tray_refresh_async()

    def toggle_minimize_badge(self) -> None:
        if self.minimized_to_badge:
            self.restore_from_badge()
        else:
            self.minimize_to_badge()

    def restore_last_size(self) -> None:
        if self.minimized_to_badge:
            self.restore_from_badge(restore_rect=True)
            return
        if not self.visible:
            self.set_visible(True)

        target_rect = self.previous_rect or self.last_open_rect
        if target_rect:
            scale = getattr(self._get_form(), "_scale", 1.0) or 1.0
            logical_w = target_rect[2] / scale
            if logical_w >= 500 and self.view_mode != "browse":
                self.view_mode = "browse"
                self._sync_js_state()
            self._run_on_ui(lambda: self._apply_rect_clamped_ui(target_rect))
            self._capture_current_rect()
            self._save_config()

    def set_visible(self, show: bool) -> None:
        if show and self.minimized_to_badge:
            self.restore_from_badge()
            return

        if not show:
            self._capture_current_rect()

        with self._state_lock:
            self.visible = show

        if not show:
            self._eval_video_js(
                "window.__stealthUserPaused = true;"
                "var v=document.querySelector('video'); if(v){v.pause(); v.muted=true;}"
            )
            self.paused = True
            self._run_on_ui(lambda: (self._badge.hide_ui(), self._get_form() and self._get_form().Hide()))
        else:
            def _show_ui() -> None:
                self._badge.hide_ui()
                form = self._get_form()
                if form is None:
                    return
                form.Show()
                self._apply_visual_state_ui()

            self._run_on_ui(_show_ui)
            self._eval_video_js(
                "window.__stealthUserPaused = false;"
                "var v=document.querySelector('video'); if(v){v.muted=false; v.play().catch(function(){});}"
            )
            self.paused = False

        self._tray.refresh()

    def toggle_hide(self) -> None:
        if self.minimized_to_badge or self.visible:
            with self._state_lock:
                self.minimized_to_badge = False
            self.set_visible(False)
        else:
            self.set_visible(True)

    def toggle_click_through(self) -> None:
        with self._state_lock:
            self.click_through = not self.click_through
        self._run_on_ui(self._apply_visual_state_ui)
        self._sync_js_state()
        self._save_config()
        self._tray_refresh_async()

    def toggle_auto_dim(self) -> None:
        with self._state_lock:
            self.auto_dim = not self.auto_dim
            self._cursor_hovering = True
            self._current_alpha = self.opacity
        self._run_on_ui(self._apply_visual_state_ui)
        self._sync_js_state()
        self._save_config()
        self._tray_refresh_async()

    def set_view_mode(self, mode: str, navigate_if_standby: bool = True) -> None:
        if mode not in ("video", "browse", "camouflage"):
            return
        self._capture_current_rect(save_as_previous=True)
        with self._state_lock:
            prev_mode = self.view_mode
            self.view_mode = mode
            on_standby = "/standby" in self.current_url

        if mode == "browse":
            if navigate_if_standby and on_standby:
                self.open_youtube_home()
                return
            if prev_mode != "browse":
                self.apply_size_preset("browse")
        else:
            if prev_mode == "browse":
                mini_preset = self.preset if self.preset in SIZE_PRESETS and self.preset != "browse" else "mini"
                self.apply_size_preset(mini_preset)

        self._sync_js_state()
        self._save_config()
        self._tray_refresh_async()

    def toggle_camouflage(self) -> None:
        self.set_view_mode("video" if self.view_mode == "camouflage" else "camouflage")

    def toggle_browse_mode(self) -> None:
        self.set_view_mode("video" if self.view_mode == "browse" else "browse")

    def toggle_calm_theme(self) -> None:
        with self._state_lock:
            self.calm_theme = not self.calm_theme
        self._sync_js_state()
        self._save_config()

    def toggle_large_captions(self) -> None:
        with self._state_lock:
            self.large_captions = not self.large_captions
        self._sync_js_state()
        self._save_config()

    def toggle_pin_bar(self) -> None:
        with self._state_lock:
            self.pin_bar = not self.pin_bar
        self._sync_js_state()
        self._save_config()

    def set_theme(self, theme: str) -> None:
        theme_opacity = {
            "glass-dark": 0.78,
            "glass-light": 0.82,
            "glass-smoke": 0.68,
            "glass-clear": 0.55,
            "solid": 1.0,
            "neumorphism": 0.96,
            "vaporwave": 0.92,
            "memphis": 0.96,
            "raw": 0.96,
            "minimal": 0.96,
            "rgb": 0.94,
        }
        if theme not in theme_opacity:
            return
        with self._state_lock:
            self.theme = theme
            self.opacity = theme_opacity[theme]
            if not self.auto_dim or self._cursor_hovering:
                self._current_alpha = self.opacity
        self._run_on_ui(self._apply_visual_state_ui)
        self._sync_js_state()
        self._save_config()

    def toggle_play_pause(self) -> None:
        self._eval_video_js(
            "var v=document.querySelector('video');"
            "if(v){ if(v.paused){ window.__stealthUserPaused=false; v.play().catch(function(){}); }"
            "else { window.__stealthUserPaused=true; v.pause(); } }"
        )
        self.paused = not self.paused
        self._run_on_ui(self._badge.refresh_ui)

    def set_opacity(self, value: float) -> None:
        clamped = max(0.15, min(1.0, float(value)))
        with self._state_lock:
            self.opacity = clamped
            if not self.auto_dim or self._cursor_hovering:
                self._current_alpha = clamped
        self._run_on_ui(self._apply_visual_state_ui)
        self._sync_js_state()
        self._save_config()
        self._tray_refresh_async()

    def set_dim_opacity(self, value: float) -> None:
        clamped = max(0.10, min(0.65, float(value)))
        with self._state_lock:
            self.dim_opacity = clamped
        self._sync_js_state()
        self._save_config()

    def set_hot_corner(self, corner: str) -> None:
        if corner not in ("top_left", "top_right", "bottom_left", "bottom_right", "off"):
            return
        with self._state_lock:
            self.hot_corner = corner
        self._sync_js_state()
        self._save_config()
        self._tray_refresh_async()

    def open_support_url(self) -> None:
        def _launch() -> None:
            try:
                res = ctypes.windll.shell32.ShellExecuteW(None, "open", SUPPORT_URL, None, None, 1)
                if res <= 32:
                    os.startfile(SUPPORT_URL)
            except Exception:
                try:
                    subprocess.Popen(["explorer.exe", SUPPORT_URL])
                except Exception:
                    pass

        threading.Thread(target=_launch, daemon=True).start()

    def _compute_corner_xy(self, corner: str, w: int, h: int) -> tuple[int, int]:
        left, top, right, bottom = get_work_area()
        margin = 12
        if corner == "bottom_left":
            return left + margin, max(top + margin, bottom - h - margin)
        if corner == "top_right":
            return max(left + margin, right - w - margin), top + margin
        if corner == "top_left":
            return left + margin, top + margin
        return max(left + margin, right - w - margin), max(top + margin, bottom - h - margin)

    def _resize_and_snap_ui(self, logical_w: int, logical_h: int, corner: str) -> None:
        form = self._get_form()
        if form is None:
            return
        hwnd = int(form.Handle.ToInt32())
        scale = getattr(form, "_scale", 1.0) or 1.0
        left, top, right, bottom = get_work_area()
        max_w = max(240, right - left - 24)
        max_h = max(160, bottom - top - 24)
        phys_w = min(max_w, int(logical_w * scale))
        phys_h = min(max_h, int(logical_h * scale))
        x, y = self._compute_corner_xy(corner, phys_w, phys_h)
        set_window_rect_physical(hwnd, x, y, phys_w, phys_h)
        self.last_open_rect = [x, y, phys_w, phys_h]

    def resize_edge(self, edge: str, dx: int, dy: int) -> None:
        def _resize() -> None:
            form = self._get_form()
            if form is None:
                return
            hwnd = int(form.Handle.ToInt32())
            rect = get_window_rect_physical(hwnd)
            if not rect:
                return
            scale = getattr(form, "_scale", 1.0) or 1.0
            min_w = int(180 * scale)
            min_h = int(100 * scale)

            x, y, w, h = rect
            new_x, new_y, new_w, new_h = x, y, w, h

            if "e" in edge:
                new_w = max(min_w, w + dx)
            if "s" in edge:
                new_h = max(min_h, h + dy)
            if "w" in edge:
                proposed_w = max(min_w, w - dx)
                new_x = x + (w - proposed_w)
                new_w = proposed_w
            if "n" in edge:
                proposed_h = max(min_h, h - dy)
                new_y = y + (h - proposed_h)
                new_h = proposed_h

            set_window_rect_physical(hwnd, new_x, new_y, new_w, new_h)
            self.last_open_rect = [new_x, new_y, new_w, new_h]
            self.previous_rect = [new_x, new_y, new_w, new_h]

        self._run_on_ui(_resize)

    def start_edge_resize(self, edge: str) -> None:
        """Track physical cursor globally while left mouse button is held for smooth edge/corner stretch."""
        if self._resizing_active:
            return
        hwnd = self._get_hwnd()
        anchor_rect = get_window_rect_physical(hwnd)
        anchor_pt = get_cursor_pos()
        if not hwnd or not anchor_rect or not anchor_pt:
            return

        form = self._get_form()
        scale = getattr(form, "_scale", 1.0) or 1.0
        min_w = int(180 * scale)
        min_h = int(100 * scale)
        ax, ay, aw, ah = anchor_rect
        px0, py0 = anchor_pt
        edge_map = {"t": "n", "b": "s", "l": "w", "r": "e"}
        norm_edge = "".join(edge_map.get(ch, ch) for ch in edge)

        def _loop() -> None:
            self._resizing_active = True
            last_rect = (ax, ay, aw, ah)
            try:
                deadline = time.monotonic() + 60.0
                while not self._stop_event.is_set() and time.monotonic() < deadline and is_left_mouse_down():
                    pt = get_cursor_pos()
                    if pt:
                        dx = pt[0] - px0
                        dy = pt[1] - py0
                        nx, ny, nw, nh = ax, ay, aw, ah
                        if "e" in norm_edge:
                            nw = max(min_w, aw + dx)
                        if "s" in norm_edge:
                            nh = max(min_h, ah + dy)
                        if "w" in norm_edge:
                            nw = max(min_w, aw - dx)
                            nx = ax + (aw - nw)
                        if "n" in norm_edge:
                            nh = max(min_h, ah - dy)
                            ny = ay + (ah - nh)

                        cand = (nx, ny, nw, nh)
                        if cand != last_rect:
                            last_rect = cand
                            self._run_on_ui(lambda r=cand: set_window_rect_physical(hwnd, r[0], r[1], r[2], r[3]))
                    time.sleep(0.012)
                self.last_open_rect = list(last_rect)
                self.previous_rect = list(last_rect)
                self._save_config()
            finally:
                self._resizing_active = False

        threading.Thread(target=_loop, name="StealthEdgeResize", daemon=True).start()

    def apply_size_preset(self, preset_name: str) -> None:
        dims = SIZE_PRESETS.get(preset_name)
        if not dims:
            return
        self._capture_current_rect(save_as_previous=True)
        with self._state_lock:
            if preset_name != "browse":
                self.preset = preset_name
        self._run_on_ui(lambda: self._resize_and_snap_ui(dims[0], dims[1], self.corner))
        self._save_config()

    def snap_corner(self, corner: str) -> None:
        with self._state_lock:
            self.corner = corner

        def _snap() -> None:
            form = self._get_form()
            if form is None:
                return
            hwnd = int(form.Handle.ToInt32())
            rect = get_window_rect_physical(hwnd)
            if not rect:
                return
            _, _, w, h = rect
            x, y = self._compute_corner_xy(corner, w, h)
            set_window_rect_physical(hwnd, x, y, w, h)
            self.last_open_rect = [x, y, w, h]

        self._run_on_ui(_snap)
        self._save_config()

    def start_drag(self) -> None:
        def _drag() -> None:
            start_native_drag(self._get_hwnd())
            self._capture_current_rect()

        self._run_on_ui(_drag)

    def _eval_video_js(self, script: str) -> None:
        if not self._window:
            return

        def _worker() -> None:
            try:
                if self._window:
                    self._window.run_js(script)
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    def quit_app(self) -> None:
        self._capture_current_rect()
        self._save_config(immediate=True)
        self._allow_close = True
        self._stop_event.set()

        def _close_all() -> None:
            self._badge.close_ui()
            form = self._get_form()
            if form is not None:
                if not form.Visible:
                    form.Opacity = 0.0
                    form.Show()
                form.Close()

        self._run_on_ui(_close_all)

    def run(self) -> None:
        os.makedirs(PROFILE_DIR, exist_ok=True)
        self._bridge.start()
        self._tray.start()
        self._hotkeys.start()

        dim_thread = threading.Thread(target=self._auto_dim_loop, name="StealthAutoDim", daemon=True)
        dim_thread.start()

        js_api = JSBridgeAPI(self)
        self._window = webview.create_window(
            title="Stream Society",
            url=self.current_url,
            js_api=js_api,
            width=760,
            height=520,
            min_size=(180, 100),
            frameless=True,
            easy_drag=False,
            on_top=True,
            shadow=True,
            resizable=True,
            background_color="#0B1120",
        )
        self._window.events.shown += self._on_shown
        self._window.events.loaded += self._on_loaded
        self._window.events.closing += self._on_closing

        try:
            webview.start(
                gui="edgechromium",
                private_mode=False,
                storage_path=PROFILE_DIR,
                icon=ICON_PATH if os.path.isfile(ICON_PATH) else None,
            )
        finally:
            self._stop_event.set()
            self._hotkeys.stop()
            self._tray.stop()
            self._bridge.stop()


def _current_exe_path() -> str:
    target = sys.executable if getattr(sys, "frozen", False) else __file__
    return os.path.normcase(os.path.abspath(target))


def _fetch_running_status(timeout: float = 0.8) -> dict[str, Any] | None:
    try:
        req = urllib.request.Request(f"http://{BRIDGE_HOST}:{BRIDGE_PORT}/status", method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return None


def _terminate_pid_win32(pid: int) -> None:
    if pid <= 0 or pid == os.getpid():
        return
    try:
        handle = ctypes.windll.kernel32.OpenProcess(0x0001, False, int(pid))
        if handle:
            try:
                ctypes.windll.kernel32.TerminateProcess(handle, 0)
            finally:
                ctypes.windll.kernel32.CloseHandle(handle)
    except Exception:
        pass


def _wake_existing_instance() -> bool:
    running = _fetch_running_status(timeout=0.8)
    if running is None:
        return False

    running_ver = running.get("version")
    running_exe = running.get("exe_path")
    running_pid = running.get("pid")

    same_version = running_ver == APP_VERSION
    same_path = bool(running_exe) and (
        os.path.normcase(os.path.abspath(str(running_exe))) == _current_exe_path()
    )

    if same_version and same_path:
        try:
            req = urllib.request.Request(
                f"http://{BRIDGE_HOST}:{BRIDGE_PORT}/control",
                data=json.dumps({"action": "show"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=1.0) as resp:
                return resp.status == 200
        except Exception:
            return False

    # Running instance is an older version or launched from another path: replace it cleanly
    try:
        req = urllib.request.Request(
            f"http://{BRIDGE_HOST}:{BRIDGE_PORT}/control",
            data=json.dumps({"action": "quit"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=1.5):
            pass
    except Exception:
        pass

    deadline = time.monotonic() + 3.5
    while time.monotonic() < deadline:
        time.sleep(0.12)
        if _fetch_running_status(timeout=0.35) is None:
            time.sleep(0.15)
            return False

    if isinstance(running_pid, int):
        _terminate_pid_win32(running_pid)
    else:
        try:
            subprocess.run(
                ["taskkill", "/F", "/FI", f"PID ne {os.getpid()}", "/IM", "StreamSociety.exe"],
                capture_output=True,
                creationflags=0x08000000,
                timeout=3,
            )
        except Exception:
            pass

    for _ in range(15):
        time.sleep(0.1)
        if _fetch_running_status(timeout=0.25) is None:
            break
    time.sleep(0.15)
    return False


if __name__ == "__main__":
    if _wake_existing_instance():
        sys.exit(0)
    StealthTubeApp().run()
