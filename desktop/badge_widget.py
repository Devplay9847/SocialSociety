"""Native lightweight corner/edge floating badge for minimized Stream Society."""

from __future__ import annotations

import math
import os
import sys
from typing import TYPE_CHECKING, Callable

import clr

clr.AddReference("System.Windows.Forms")
clr.AddReference("System.Drawing")
import System.Drawing as Drawing  # type: ignore  # noqa: E402
import System.Drawing.Drawing2D as Drawing2D  # type: ignore  # noqa: E402
import System.Windows.Forms as WinForms  # type: ignore  # noqa: E402

from win32_utils import (  # type: ignore  # noqa: E402
    GWL_EXSTYLE,
    HWND_TOPMOST,
    SWP_FRAMECHANGED,
    SWP_NOACTIVATE,
    SWP_NOMOVE,
    SWP_NOSIZE,
    WS_EX_APPWINDOW,
    WS_EX_LAYERED,
    WS_EX_NOACTIVATE,
    WS_EX_TOOLWINDOW,
    get_work_area,
    set_window_rect_physical,
    user32,
)

if TYPE_CHECKING:
    from app import StealthTubeApp


def _rounded_rect_path(x: float, y: float, w: float, h: float, r: float) -> Drawing2D.GraphicsPath:
    path = Drawing2D.GraphicsPath()
    d = r * 2.0
    path.AddArc(x, y, d, d, 180, 90)
    path.AddArc(x + w - d, y, d, d, 270, 90)
    path.AddArc(x + w - d, y + h - d, d, d, 0, 90)
    path.AddArc(x, y + h - d, d, d, 90, 90)
    path.CloseFigure()
    return path


class CornerBadge:
    """Floating stealth pill badge that snaps to any screen corner or edge when minimized."""

    LOGICAL_W = 104
    LOGICAL_H = 28

    def __init__(self, app: StealthTubeApp) -> None:
        self._app = app
        self._form: WinForms.Form | None = None
        self._logo_bmp: Drawing.Bitmap | None = self._load_logo_bitmap()
        self._dragging = False
        self._moved = False
        self._hovered = False
        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._visible = False
        self._edge = app.badge_edge
        self._y_ratio = app.badge_y_ratio

    @staticmethod
    def _load_logo_bitmap() -> Drawing.Bitmap | None:
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        logo_path = os.path.join(base, "app_logo.png")
        if os.path.isfile(logo_path):
            try:
                return Drawing.Bitmap(logo_path)
            except Exception:
                return None
        return None

    def _ensure_form(self) -> WinForms.Form:
        if self._form is not None:
            return self._form

        form = WinForms.Form()
        form.FormBorderStyle = getattr(WinForms.FormBorderStyle, "None")
        form.ShowInTaskbar = False
        form.TopMost = True
        form.StartPosition = WinForms.FormStartPosition.Manual
        form.Size = Drawing.Size(self.LOGICAL_W, self.LOGICAL_H)
        form.BackColor = Drawing.Color.FromArgb(15, 23, 42)
        form.Opacity = 0.72
        form.Cursor = WinForms.Cursors.Hand

        ctx = WinForms.ContextMenuStrip()
        ctx.Items.Add("Restore Last Size (Ctrl+Alt+-)").Click += lambda *_: self._app.restore_from_badge()
        ctx.Items.Add("Play / Pause (Ctrl+Alt+P)").Click += lambda *_: self._app.toggle_play_pause()
        snap_menu = WinForms.ToolStripMenuItem("Attach Edge / Corner")
        for label, key in [
            ("Bottom-Right (Clock)", "bottom_right"),
            ("Bottom-Left", "bottom_left"),
            ("Top-Right", "top_right"),
            ("Top-Left", "top_left"),
            ("Right Screen Edge", "right_edge"),
            ("Left Screen Edge", "left_edge"),
        ]:
            k = key
            snap_menu.DropDownItems.Add(label).Click += (lambda *_, edge=k: self.snap_to(edge))
        ctx.Items.Add(snap_menu)
        ctx.Items.Add(WinForms.ToolStripSeparator())
        ctx.Items.Add("Shutdown Stream Society").Click += lambda *_: self._app.quit_app()
        form.ContextMenuStrip = ctx

        form.Paint += self._on_paint
        form.MouseEnter += self._on_mouse_enter
        form.MouseLeave += self._on_mouse_leave
        form.MouseDown += self._on_mouse_down
        form.MouseMove += self._on_mouse_move
        form.MouseUp += self._on_mouse_up
        form.Resize += lambda *_: self._update_region()

        self._form = form
        return form

    def _scale(self) -> float:
        if self._form is None:
            return 1.0
        try:
            return user32.GetDpiForWindow(int(self._form.Handle.ToInt32())) / 96.0
        except Exception:
            return 1.0

    def _update_region(self) -> None:
        if self._form is None:
            return
        w = max(20, self._form.Width)
        h = max(16, self._form.Height)
        path = _rounded_rect_path(0, 0, w, h, h / 2.0)
        self._form.Region = Drawing.Region(path)

    def _apply_ex_styles(self) -> None:
        if self._form is None:
            return
        hwnd = int(self._form.Handle.ToInt32())
        style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
        style |= WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        style &= ~WS_EX_APPWINDOW
        user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style)
        user32.SetWindowPos(
            hwnd,
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED,
        )

    def _on_paint(self, sender, e) -> None:
        g = e.Graphics
        g.SmoothingMode = Drawing2D.SmoothingMode.AntiAlias
        w = float(sender.Width)
        h = float(sender.Height)
        scale = max(1.0, self._scale())

        bg = Drawing.Color.FromArgb(15, 23, 42)
        border_col = Drawing.Color.FromArgb(96, 165, 250) if self._hovered else Drawing.Color.FromArgb(71, 85, 105)
        dot_col = Drawing.Color.FromArgb(245, 158, 11) if self._app.paused else Drawing.Color.FromArgb(34, 197, 94)

        with _rounded_rect_path(0.5, 0.5, w - 1.5, h - 1.5, (h - 1.5) / 2.0) as path:
            brush = Drawing.SolidBrush(bg)
            pen = Drawing.Pen(border_col, max(1.0, 1.2 * scale))
            g.FillPath(brush, path)
            g.DrawPath(pen, path)
            brush.Dispose()
            pen.Dispose()

        if self._logo_bmp is not None:
            icon_sz = 16.0 * scale
            icon_x = 7.0 * scale
            icon_y = (h - icon_sz) / 2.0
            prev_interp = g.InterpolationMode
            g.InterpolationMode = Drawing2D.InterpolationMode.HighQualityBicubic
            g.DrawImage(self._logo_bmp, icon_x, icon_y, icon_sz, icon_sz)
            g.InterpolationMode = prev_interp
            dot_d = 5.5 * scale
            dot_x = icon_x + icon_sz - dot_d * 0.6
            dot_y = icon_y + icon_sz - dot_d * 0.6
            dot_brush = Drawing.SolidBrush(dot_col)
            g.FillEllipse(dot_brush, dot_x, dot_y, dot_d, dot_d)
            dot_brush.Dispose()
            text_left = 27.0 * scale
        else:
            dot_d = 7.0 * scale
            dot_x = 10.0 * scale
            dot_y = (h - dot_d) / 2.0
            dot_brush = Drawing.SolidBrush(dot_col)
            g.FillEllipse(dot_brush, dot_x, dot_y, dot_d, dot_d)
            dot_brush.Dispose()
            text_left = 22.0 * scale

        font = Drawing.Font("Segoe UI", 8.5, Drawing.FontStyle.Bold)
        text_brush = Drawing.SolidBrush(Drawing.Color.FromArgb(226, 232, 240))
        label = "Stream" if not self._hovered else "Restore"
        sf = Drawing.StringFormat()
        sf.LineAlignment = Drawing.StringAlignment.Center
        sf.Alignment = Drawing.StringAlignment.Near
        g.DrawString(label, font, text_brush, Drawing.RectangleF(text_left, 0.0, w - text_left - 14.0 * scale, h), sf)

        arrow_brush = Drawing.SolidBrush(Drawing.Color.FromArgb(147, 197, 253))
        sf_r = Drawing.StringFormat()
        sf_r.LineAlignment = Drawing.StringAlignment.Center
        sf_r.Alignment = Drawing.StringAlignment.Far
        g.DrawString("↗", font, arrow_brush, Drawing.RectangleF(0.0, 0.0, w - 9.0 * scale, h), sf_r)

        font.Dispose()
        text_brush.Dispose()
        arrow_brush.Dispose()
        sf.Dispose()
        sf_r.Dispose()

    def _on_mouse_enter(self, *_args) -> None:
        self._hovered = True
        if self._form:
            self._form.Opacity = 0.96
            self._form.Invalidate()

    def _on_mouse_leave(self, *_args) -> None:
        self._hovered = False
        if self._form and not self._dragging:
            self._form.Opacity = 0.72
            self._form.Invalidate()

    def _on_mouse_down(self, sender, e) -> None:
        if e.Button == WinForms.MouseButtons.Left:
            self._dragging = True
            self._moved = False
            pt = WinForms.Cursor.Position
            self._drag_offset_x = pt.X - sender.Left
            self._drag_offset_y = pt.Y - sender.Top
        elif e.Button == WinForms.MouseButtons.Middle:
            self._app.toggle_play_pause()
            sender.Invalidate()

    def _on_mouse_move(self, sender, e) -> None:
        if not self._dragging:
            return
        pt = WinForms.Cursor.Position
        new_x = pt.X - self._drag_offset_x
        new_y = pt.Y - self._drag_offset_y
        if math.hypot(new_x - sender.Left, new_y - sender.Top) >= 5:
            self._moved = True
        if self._moved:
            sender.Left = new_x
            sender.Top = new_y

    def _on_mouse_up(self, sender, e) -> None:
        if e.Button != WinForms.MouseButtons.Left:
            return
        was_moved = self._moved
        self._dragging = False
        self._moved = False
        if not was_moved:
            self._app.restore_from_badge()
            return
        self._snap_nearest_edge()

    def _snap_nearest_edge(self) -> None:
        if self._form is None:
            return
        left, top, right, bottom = get_work_area()
        w = self._form.Width
        h = self._form.Height
        cx = self._form.Left + w / 2.0
        cy = self._form.Top + h / 2.0

        mid_x = (left + right) / 2.0
        corner_thresh_y = 75
        self._y_ratio = max(0.05, min(0.95, (cy - top) / max(1, bottom - top)))

        if cy <= top + corner_thresh_y:
            edge = "top_left" if cx < mid_x else "top_right"
        elif cy >= bottom - corner_thresh_y:
            edge = "bottom_left" if cx < mid_x else "bottom_right"
        else:
            edge = "left_edge" if cx < mid_x else "right_edge"

        self.snap_to(edge)

    def snap_to(self, edge: str) -> None:
        self._edge = edge
        self._app.update_badge_position(edge, self._y_ratio)
        if self._form is None:
            return
        left, top, right, bottom = get_work_area()
        scale = self._scale()
        w = int(self.LOGICAL_W * scale)
        h = int(self.LOGICAL_H * scale)
        pad = 6

        if edge == "bottom_left":
            x, y = left + pad, bottom - h - pad
        elif edge == "top_right":
            x, y = right - w - pad, top + pad
        elif edge == "top_left":
            x, y = left + pad, top + pad
        elif edge == "right_edge":
            x = right - w - 2
            y = max(top + pad, min(bottom - h - pad, int(top + (bottom - top) * self._y_ratio - h / 2)))
        elif edge == "left_edge":
            x = left + 2
            y = max(top + pad, min(bottom - h - pad, int(top + (bottom - top) * self._y_ratio - h / 2)))
        else:
            x, y = right - w - pad, bottom - h - pad

        set_window_rect_physical(int(self._form.Handle.ToInt32()), x, y, w, h)
        self._update_region()

    def warm_up(self) -> None:
        """Pre-create, style, and position the hidden badge form for instant (<5ms) display."""
        form = self._ensure_form()
        _ = form.Handle
        self._apply_ex_styles()
        self.snap_to(self._app.badge_edge)
        form.Hide()
        self._visible = False

    @property
    def hwnd(self) -> int:
        if self._form is None:
            return 0
        try:
            return int(self._form.Handle.ToInt32())
        except Exception:
            return 0

    def show_ui(self) -> None:
        form = self._ensure_form()
        self._edge = self._app.badge_edge
        self._y_ratio = self._app.badge_y_ratio
        form.Show()
        self._apply_ex_styles()
        self.snap_to(self._edge)
        form.Invalidate()
        self._visible = True

    def hide_ui(self) -> None:
        self._visible = False
        if self._form is not None:
            self._form.Hide()

    def refresh_ui(self) -> None:
        if self._form is not None and self._visible:
            self._form.Invalidate()

    def close_ui(self) -> None:
        if self._form is not None:
            try:
                self._form.Close()
                self._form.Dispose()
            except Exception:
                pass
            self._form = None
