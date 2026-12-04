"""System tray icon and menu controller for Stream Society."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

from PIL import Image, ImageDraw
import pystray

if TYPE_CHECKING:
    from app import StealthTubeApp


def _build_tray_image(icon_path: str | None) -> Image.Image:
    if icon_path and os.path.isfile(icon_path):
        try:
            return Image.open(icon_path)
        except Exception:
            pass
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([4, 4, 60, 60], radius=12, fill=(15, 23, 42, 255), outline=(59, 130, 246, 255), width=4)
    draw.rounded_rectangle([28, 30, 50, 48], radius=4, fill=(59, 130, 246, 240))
    return img


class TrayManager:
    """Manages the Windows notification-area icon and dynamic stealth controls."""

    def __init__(self, app: StealthTubeApp, icon_path: str | None = None) -> None:
        self._app = app
        self._image = _build_tray_image(icon_path)
        self._icon: pystray.Icon | None = None

    def start(self) -> None:
        self._icon = pystray.Icon(
            name="Stream Society",
            icon=self._image,
            title="Stream Society",
            menu=self._build_menu(),
        )
        self._icon.run_detached()

    def stop(self) -> None:
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass

    def refresh(self) -> None:
        if self._icon:
            try:
                self._icon.update_menu()
            except Exception:
                pass

    def _build_menu(self) -> pystray.Menu:
        item = pystray.MenuItem
        return pystray.Menu(
            item(
                lambda _: "Restore / Maximize (Alt+`)" if self._app.minimized_to_badge else "Minimize to Badge (Alt+`)",
                lambda *_: self._app.toggle_minimize_badge(),
                default=True,
            ),
            item(
                "Restore Last Open Size (Ctrl+Alt+R)",
                lambda *_: self._app.restore_last_size(),
            ),
            item(
                lambda _: "Boss Hide (Ctrl+Alt+H)" if self._app.visible else "Show from Boss Hide (Ctrl+Alt+H)",
                lambda *_: self._app.toggle_hide(),
            ),
            item(
                "View Mode",
                pystray.Menu(
                    item("Full YouTube Home / Browse (Ctrl+Alt+Y)", lambda *_: self._app.set_view_mode("browse"), checked=lambda _: self._app.view_mode == "browse"),
                    item("Mini Video Only", lambda *_: self._app.set_view_mode("video"), checked=lambda _: self._app.view_mode == "video"),
                    item("Terminal Logs Camo (Ctrl+Alt+M)", lambda *_: self._app.set_view_mode("camouflage"), checked=lambda _: self._app.view_mode == "camouflage"),
                ),
            ),
            item(
                "Auto-Dim on Mouse Away (Ctrl+Alt+D)",
                lambda *_: self._app.toggle_auto_dim(),
                checked=lambda _: self._app.auto_dim,
            ),
            pystray.Menu.SEPARATOR,
            item(
                "Hover Opacity",
                pystray.Menu(
                    item("25% (Ultra Ghost)", lambda *_: self._app.set_opacity(0.25), checked=lambda _: abs(self._app.opacity - 0.25) < 0.04),
                    item("45% (Subtle)", lambda *_: self._app.set_opacity(0.45), checked=lambda _: abs(self._app.opacity - 0.45) < 0.04),
                    item("65% (Balanced)", lambda *_: self._app.set_opacity(0.65), checked=lambda _: abs(self._app.opacity - 0.65) < 0.04),
                    item("85% (Clear)", lambda *_: self._app.set_opacity(0.85), checked=lambda _: abs(self._app.opacity - 0.85) < 0.04),
                    item("100% (Solid)", lambda *_: self._app.set_opacity(1.0), checked=lambda _: abs(self._app.opacity - 1.0) < 0.04),
                ),
            ),
            item(
                "Player Size",
                pystray.Menu(
                    item("Micro (192 x 108)", lambda *_: self._app.apply_size_preset("micro")),
                    item("Mini (280 x 158)", lambda *_: self._app.apply_size_preset("mini")),
                    item("Compact (384 x 216)", lambda *_: self._app.apply_size_preset("compact")),
                    item("Medium (480 x 270)", lambda *_: self._app.apply_size_preset("medium")),
                    item("Browse (760 x 520)", lambda *_: self._app.apply_size_preset("browse")),
                ),
            ),
            item(
                "Zero-Key Hot Corner",
                pystray.Menu(
                    item("Top-Left Corner (Default)", lambda *_: self._app.set_hot_corner("top_left"), checked=lambda _: self._app.hot_corner == "top_left"),
                    item("Top-Right Corner", lambda *_: self._app.set_hot_corner("top_right"), checked=lambda _: self._app.hot_corner == "top_right"),
                    item("Bottom-Left Corner", lambda *_: self._app.set_hot_corner("bottom_left"), checked=lambda _: self._app.hot_corner == "bottom_left"),
                    item("Bottom-Right Corner", lambda *_: self._app.set_hot_corner("bottom_right"), checked=lambda _: self._app.hot_corner == "bottom_right"),
                    item("Off", lambda *_: self._app.set_hot_corner("off"), checked=lambda _: self._app.hot_corner == "off"),
                ),
            ),
            item(
                "Snap to Corner",
                pystray.Menu(
                    item("Above Clock (Bottom-Right)", lambda *_: self._app.snap_corner("bottom_right")),
                    item("Bottom-Left", lambda *_: self._app.snap_corner("bottom_left")),
                    item("Top-Right", lambda *_: self._app.snap_corner("top_right")),
                    item("Top-Left", lambda *_: self._app.snap_corner("top_left")),
                ),
            ),
            pystray.Menu.SEPARATOR,
            item("Play / Pause (Ctrl+Alt+P)", lambda *_: self._app.toggle_play_pause()),
            item("Open YouTube Home", lambda *_: self._app.open_youtube_home()),
            item("About • Buy Me a Coffee", lambda *_: self._app.open_support_url()),
            item("Shutdown Stream Society", lambda *_: self._app.quit_app()),
        )
