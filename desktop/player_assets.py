"""Local HTML views and Trusted-Types-safe YouTube injection scripts."""

from __future__ import annotations

import base64
import io
import json
import os
import sys
from typing import Any


def _load_logo_data_uri() -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    logo_path = os.path.join(base, "app_logo.png")
    if not os.path.isfile(logo_path):
        return ""
    try:
        from PIL import Image

        with Image.open(logo_path) as im:
            small = im.convert("RGBA").resize((48, 48), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            small.save(buf, format="PNG", optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except Exception:
        try:
            with open(logo_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            return f"data:image/png;base64,{b64}"
        except Exception:
            return ""


LOGO_DATA_URI = _load_logo_data_uri()


STANDBY_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Stream Society</title>
  <style>
    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      width: 100%;
      height: 100%;
      background: #0b1120;
      color: #e2e8f0;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      overflow: hidden;
      user-select: none;
    }
    button:focus-visible, input:focus-visible {
      outline: 2px solid #60a5fa;
      outline-offset: 1px;
    }
    .shell {
      display: flex;
      flex-direction: column;
      height: 100%;
      border: 1px solid #1e293b;
    }
    .topbar {
      height: 34px;
      background: #020617;
      border-bottom: 1px solid #1e293b;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 8px;
      cursor: move;
      font-size: 12px;
      color: #94a3b8;
      gap: 6px;
    }
    .topbar-left {
      display: flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
      overflow: hidden;
      white-space: nowrap;
    }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #22c55e;
      flex-shrink: 0;
    }
    .brand-logo {
      width: 18px;
      height: 18px;
      border-radius: 5px;
      object-fit: cover;
      flex-shrink: 0;
      display: block;
    }
    .topbar-actions {
      display: flex;
      gap: 4px;
      flex-shrink: 0;
    }
    .tbtn {
      background: #1e293b;
      color: #cbd5e1;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 3px 8px;
      font-size: 11px;
      cursor: pointer;
    }
    .tbtn:hover { background: #334155; color: #fff; }
    .tbtn.power:hover { background: #991b1b; border-color: #ef4444; }
    .main {
      flex: 1;
      padding: 14px;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 10px;
      overflow-y: auto;
    }
    .title {
      font-size: 14px;
      font-weight: 600;
      color: #f8fafc;
    }
    .sub {
      font-size: 12px;
      color: #94a3b8;
      line-height: 1.4;
    }
    .row {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }
    input[type="text"] {
      flex: 1;
      min-width: 140px;
      background: #1e293b;
      border: 1px solid #334155;
      color: #f8fafc;
      border-radius: 6px;
      padding: 7px 9px;
      font-size: 12px;
    }
    .go-btn {
      background: #2563eb;
      color: #fff;
      border: none;
      border-radius: 6px;
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    .go-btn:hover { background: #1d4ed8; }
    .secondary-btn {
      background: #1e293b;
      color: #e2e8f0;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 7px 10px;
      font-size: 12px;
      cursor: pointer;
    }
    .secondary-btn:hover { background: #334155; }
    .edge { position: fixed; z-index: 9999; background: rgba(0, 0, 0, 0.001); touch-action: none; }
    .edge-t { top: 0; left: 14px; right: 14px; height: 6px; cursor: ns-resize; }
    .edge-b { bottom: 0; left: 14px; right: 14px; height: 7px; cursor: ns-resize; }
    .edge-l { left: 0; top: 14px; bottom: 14px; width: 7px; cursor: ew-resize; }
    .edge-r { right: 0; top: 14px; bottom: 14px; width: 7px; cursor: ew-resize; }
    .edge-nw { top: 0; left: 0; width: 14px; height: 14px; cursor: nwse-resize; }
    .edge-ne { top: 0; right: 0; width: 14px; height: 14px; cursor: nesw-resize; }
    .edge-sw { bottom: 0; left: 0; width: 14px; height: 14px; cursor: nesw-resize; }
    .edge-se { bottom: 0; right: 0; width: 14px; height: 14px; cursor: nwse-resize; }
  </style>
</head>
<body>
  <div class="shell">
    <div class="topbar" id="dragBar" role="toolbar" aria-label="Stream Society Quick Bar">
      <div class="topbar-left">
        __STANDBY_LOGO_TAG__
        <span class="dot" aria-hidden="true"></span>
        <span>Stream Society</span>
      </div>
      <div class="topbar-actions">
        <button class="tbtn" type="button" id="btnHome">YouTube Home</button>
        <button class="tbtn" type="button" id="btnMin" title="Minimize to corner badge (Ctrl+Alt+-)">—</button>
        <button class="tbtn power" type="button" id="btnQuit" title="Shutdown Stream Society">⏻</button>
      </div>
    </div>
    <div class="main">
      <div class="title">Open YouTube or Paste Link</div>
      <div class="sub">Press <b>Alt+G</b> in Chrome, search below, or launch YouTube Home:</div>
      <form class="row" id="urlForm">
        <input id="urlInput" type="text" aria-label="YouTube search or video URL" placeholder="Search YouTube or paste URL..." />
        <button class="go-btn" type="submit">Open</button>
        <button class="secondary-btn" type="button" id="btnOpenHome">YouTube Home</button>
      </form>
    </div>
  </div>
  <div class="edge edge-t" data-edge="t"></div>
  <div class="edge edge-b" data-edge="b"></div>
  <div class="edge edge-l" data-edge="l"></div>
  <div class="edge edge-r" data-edge="r"></div>
  <div class="edge edge-nw" data-edge="nw"></div>
  <div class="edge edge-ne" data-edge="ne"></div>
  <div class="edge edge-sw" data-edge="sw"></div>
  <div class="edge edge-se" data-edge="se"></div>
  <script>
    document.getElementById("dragBar").addEventListener("mousedown", (e) => {
      if (e.target.closest("button")) return;
      window.pywebview?.api?.start_drag();
    });
    document.getElementById("btnMin").addEventListener("click", () => window.pywebview?.api?.minimize_to_badge());
    document.getElementById("btnQuit").addEventListener("click", () => window.pywebview?.api?.quit_app());
    document.getElementById("btnHome").addEventListener("click", () => window.pywebview?.api?.open_youtube_home());
    document.getElementById("btnOpenHome").addEventListener("click", () => window.pywebview?.api?.open_youtube_home());
    document.getElementById("urlForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const val = document.getElementById("urlInput").value.trim();
      if (!val) return;
      if (val.includes("youtube.com") || val.includes("youtu.be") || /^[A-Za-z0-9_-]{11}$/.test(val)) {
        window.pywebview?.api?.load_youtube_url(val);
      } else {
        window.pywebview?.api?.search_youtube(val);
      }
    });
    document.querySelectorAll(".edge").forEach((el) => {
      el.addEventListener("mousedown", (e) => {
        if (e.button !== 0) return;
        e.preventDefault(); e.stopPropagation();
        window.pywebview?.api?.start_edge_resize(el.dataset.edge);
      });
    });
  </script>
</body>
</html>
"""


_YOUTUBE_INJECT_TEMPLATE = r"""
(() => {
  const SVG_NS = "http://www.w3.org/2000/svg";
  const INITIAL_START = __START_SECONDS__;
  const INITIAL_STATE = __INITIAL_STATE__;

  const STYLE_ID = "st-stealth-style";
  const HUD_ID = "st-hud-bar";
  const DRAWER_ID = "st-a11y-drawer";
  const CAMO_ID = "st-terminal-camo";
  const CAPTION_LOG_ID = "st-caption-log";
  const RESIZERS_ID = "st-resizers";

  let state = {
    view_mode: INITIAL_STATE.view_mode || "browse",
    opacity: INITIAL_STATE.opacity ?? 0.85,
    dim_opacity: INITIAL_STATE.dim_opacity ?? 0.22,
    click_through: Boolean(INITIAL_STATE.click_through),
    auto_dim: Boolean(INITIAL_STATE.auto_dim),
    calm_theme: Boolean(INITIAL_STATE.calm_theme),
    large_captions: Boolean(INITIAL_STATE.large_captions),
    pin_bar: Boolean(INITIAL_STATE.pin_bar),
    theme: INITIAL_STATE.theme || "glass-dark",
    hot_corner: INITIAL_STATE.hot_corner || "top_left",
    corner: INITIAL_STATE.corner || "bottom_right"
  };

  function isWatchPage() {
    const p = location.pathname;
    return p.startsWith("/watch") || p.startsWith("/shorts") || p.startsWith("/live");
  }

  function effectiveMode() {
    if (!isWatchPage() && state.view_mode === "video") {
      return "browse";
    }
    return state.view_mode;
  }

  function getVideoEl() {
    return document.querySelector("video.html5-main-video") || document.querySelector("video");
  }

  function isCaptionsOn() {
    const subBtn = document.querySelector(".ytp-subtitles-button");
    if (subBtn) return subBtn.getAttribute("aria-pressed") === "true";
    const v = getVideoEl();
    if (v && v.textTracks) {
      for (let i = 0; i < v.textTracks.length; i++) {
        if (v.textTracks[i].mode === "showing") return true;
      }
    }
    return false;
  }

  function setCaptions(forceOn) {
    const subBtn = document.querySelector(".ytp-subtitles-button");
    if (subBtn) {
      const currently = subBtn.getAttribute("aria-pressed") === "true";
      if (forceOn === undefined || currently !== forceOn) {
        subBtn.click();
        return;
      }
    }
    const v = getVideoEl();
    if (v && v.textTracks && v.textTracks.length > 0) {
      const target = forceOn === undefined ? v.textTracks[0].mode !== "showing" : forceOn;
      for (let i = 0; i < v.textTracks.length; i++) {
        v.textTracks[i].mode = target ? "showing" : "disabled";
      }
    }
  }

  if (window.__stealthPlayerInjected) {
    if (window.__stealthSyncState) window.__stealthSyncState(INITIAL_STATE);
    return;
  }
  window.__stealthPlayerInjected = true;

  // 1. Modern Glassmorphic & Responsive CSS (Trusted-Types safe)
  if (!document.getElementById(STYLE_ID)) {
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
      html.st-mode-video, html.st-mode-video body,
      html.st-mode-camouflage, html.st-mode-camouflage body {
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        background: #000 !important;
        width: 100vw !important;
        height: 100vh !important;
      }

      html.st-mode-video ytd-masthead,
      html.st-mode-video #masthead-container,
      html.st-mode-video #secondary,
      html.st-mode-video #below,
      html.st-mode-video #comments,
      html.st-mode-video #related,
      html.st-mode-video ytd-watch-next-secondary-results-renderer,
      html.st-mode-video .ytp-chrome-top,
      html.st-mode-video .ytp-watermark,
      html.st-mode-video .ytp-pause-overlay,
      html.st-mode-video .ytp-ce-element,
      html.st-mode-video .ytp-cards-teaser,
      html.st-mode-video .ytp-endscreen-content,
      html.st-mode-camouflage ytd-masthead,
      html.st-mode-camouflage #masthead-container,
      html.st-mode-camouflage #secondary,
      html.st-mode-camouflage #below,
      html.st-mode-camouflage #comments,
      html.st-mode-camouflage #related,
      html.st-mode-camouflage ytd-watch-next-secondary-results-renderer {
        display: none !important;
      }

      html.st-mode-video #movie_player,
      html.st-mode-video .html5-video-player,
      html.st-mode-camouflage #movie_player,
      html.st-mode-camouflage .html5-video-player {
        position: fixed !important;
        inset: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
        z-index: 2147483000 !important;
        background: #000 !important;
      }

      html.st-mode-video .html5-video-container,
      html.st-mode-camouflage .html5-video-container {
        position: fixed !important;
        inset: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
      }

      html.st-mode-video video.html5-main-video,
      html.st-mode-camouflage video.html5-main-video {
        position: fixed !important;
        inset: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
        max-width: none !important;
        max-height: none !important;
        left: 0 !important;
        top: 0 !important;
        transform: none !important;
        object-fit: contain !important;
      }

      .ytp-popup.ytp-settings-menu {
        max-height: calc(100vh - 54px) !important;
        overflow-y: auto !important;
      }

      html.st-mode-browse,
      html.st-mode-browse body {
        overflow: auto !important;
      }
      html.st-mode-browse ytd-app {
        top: 0 !important;
        margin-top: 0 !important;
        padding-top: 0 !important;
      }
      html.st-mode-browse #masthead-container,
      html.st-mode-browse ytd-masthead {
        top: 34px !important;
      }
      html.st-mode-browse ytd-page-manager,
      html.st-mode-browse #page-manager {
        margin-top: 90px !important;
        padding-top: 0 !important;
      }
      html.st-mode-browse ytd-mini-guide-renderer,
      html.st-mode-browse tp-yt-app-drawer#guide {
        top: 90px !important;
      }

      html.st-calm-theme ytd-thumbnail img,
      html.st-calm-theme yt-image img,
      html.st-calm-theme #logo-icon {
        filter: saturate(0.5) brightness(0.9) !important;
      }

      html.st-large-captions .ytp-caption-segment {
        font-size: clamp(13px, 4.2vw, 22px) !important;
        line-height: 1.35 !important;
        font-weight: 600 !important;
        color: #fef08a !important;
        background: rgba(2, 6, 23, 0.92) !important;
        padding: 2px 6px !important;
        border-radius: 4px !important;
      }
      html.st-high-contrast #${HUD_ID},
      html.st-high-contrast #${DRAWER_ID} {
        background: #000000 !important;
        border-color: #facc15 !important;
        color: #ffffff !important;
      }
      html.st-high-contrast .st-btn,
      html.st-high-contrast .st-pill {
        border-color: #facc15 !important;
        color: #ffffff !important;
      }
      html.st-theme-glass-dark #${HUD_ID}, html.st-theme-glass-dark #${DRAWER_ID} {
        background: rgba(10, 14, 23, 0.58) !important;
        border-color: rgba(255, 255, 255, 0.14) !important;
        color: #e2e8f0 !important;
      }
      html.st-theme-glass-light #${HUD_ID}, html.st-theme-glass-light #${DRAWER_ID} {
        background: rgba(241, 245, 249, 0.58) !important;
        border-color: rgba(255, 255, 255, 0.45) !important;
        color: #0f172a !important;
      }
      html.st-theme-glass-light .st-btn, html.st-theme-glass-light .st-pill, html.st-theme-glass-light .st-subcard {
        background: rgba(255, 255, 255, 0.55) !important;
        border-color: rgba(148, 163, 184, 0.45) !important;
        color: #1e293b !important;
      }
      html.st-theme-glass-light .st-btn[aria-pressed="true"], html.st-theme-glass-light .st-pill[aria-pressed="true"], html.st-theme-glass-light .st-seg-btn[aria-pressed="true"] {
        background: rgba(51, 65, 85, 0.85) !important;
        color: #ffffff !important;
      }
      html.st-theme-glass-smoke #${HUD_ID}, html.st-theme-glass-smoke #${DRAWER_ID} {
        background: rgba(24, 24, 27, 0.44) !important;
        border-color: rgba(255, 255, 255, 0.12) !important;
        color: #d4d4d8 !important;
      }
      html.st-theme-glass-clear #${HUD_ID}, html.st-theme-glass-clear #${DRAWER_ID} {
        background: rgba(15, 23, 42, 0.26) !important;
        border-color: rgba(255, 255, 255, 0.10) !important;
        color: #e2e8f0 !important;
      }
      html.st-theme-solid #${HUD_ID}, html.st-theme-solid #${DRAWER_ID} {
        background: rgba(13, 17, 23, 0.98) !important;
        border-color: rgba(148, 163, 184, 0.22) !important;
        color: #e2e8f0 !important;
      }

      /* 1. Neumorphism */
      html.st-theme-neumorphism #${HUD_ID}, html.st-theme-neumorphism #${DRAWER_ID} {
        background: #E8E8E8 !important;
        color: #52525B !important;
        border: 0 !important;
        box-shadow: -8px -8px 20px #FFFFFF, 8px 8px 20px #D0D0D0 !important;
      }
      html.st-theme-neumorphism .st-subcard {
        background: #E8E8E8 !important;
        border: 0 !important;
        box-shadow: inset -3px -3px 8px #FFFFFF, inset 3px 3px 8px #D0D0D0 !important;
      }
      html.st-theme-neumorphism .st-btn, html.st-theme-neumorphism .st-pill, html.st-theme-neumorphism .st-seg-btn {
        background: #E8E8E8 !important;
        color: #3F3F46 !important;
        border: 0 !important;
        box-shadow: -3px -3px 8px #FFFFFF, 3px 3px 8px #D0D0D0 !important;
        transition: box-shadow 150ms ease !important;
      }
      html.st-theme-neumorphism .st-btn:active, html.st-theme-neumorphism .st-pill:active,
      html.st-theme-neumorphism .st-btn[aria-pressed="true"], html.st-theme-neumorphism .st-pill[aria-pressed="true"], html.st-theme-neumorphism .st-seg-btn[aria-pressed="true"] {
        background: #C8E0F4 !important;
        box-shadow: inset -3px -3px 8px #FFFFFF, inset 3px 3px 8px #D0D0D0 !important;
      }
      html.st-theme-neumorphism .st-btn:focus-visible, html.st-theme-neumorphism .st-pill:focus-visible {
        outline: 2px solid #7B68EE !important;
      }

      /* 2. Vaporwave */
      @keyframes vw-hue {
        0%, 96% { filter: none; }
        97% { filter: hue-rotate(90deg); }
        98% { filter: hue-rotate(-60deg); }
      }
      html.st-theme-vaporwave #${HUD_ID}, html.st-theme-vaporwave #${DRAWER_ID} {
        background-color: #B967FF !important;
        background-image: repeating-linear-gradient(0deg, transparent 0, transparent 2px, rgba(255,255,255,0.04) 2px, rgba(255,255,255,0.04) 4px), linear-gradient(180deg, #FF71CE 0%, #01CDFE 50%, #B967FF 100%) !important;
        color: #FFFFFF !important;
        border-color: rgba(255, 255, 255, 0.35) !important;
        text-shadow: 0 1px 2px rgba(46, 0, 80, 0.65) !important;
      }
      html.st-theme-vaporwave .st-subcard {
        background: rgba(255, 255, 255, 0.16) !important;
        border-color: rgba(255, 255, 255, 0.35) !important;
      }
      html.st-theme-vaporwave .st-card-title {
        text-shadow: 2px 2px 0 #B967FF, 4px 4px 0 #01CDFE !important;
        animation: vw-hue 12s steps(1) infinite;
      }
      html.st-theme-vaporwave .st-btn, html.st-theme-vaporwave .st-pill {
        background: rgba(255, 255, 255, 0.88) !important;
        color: #7A2BC2 !important;
        border: 0 !important;
        text-shadow: none !important;
      }
      html.st-theme-vaporwave .st-btn[aria-pressed="true"], html.st-theme-vaporwave .st-pill[aria-pressed="true"], html.st-theme-vaporwave .st-seg-btn[aria-pressed="true"] {
        background: #FFFB96 !important;
        color: #2E0050 !important;
      }

      /* 3. Memphis Design */
      html.st-theme-memphis #${HUD_ID}, html.st-theme-memphis #${DRAWER_ID} {
        background-color: #FFFEF7 !important;
        background-image: radial-gradient(#6A7BB4 1.5px, transparent 1.5px) !important;
        background-size: 18px 18px !important;
        color: #111111 !important;
        border: 3px solid #000000 !important;
        box-shadow: 6px 6px 0 #000000 !important;
      }
      html.st-theme-memphis .st-subcard {
        background: #FFCE5C !important;
        border: 2px solid #000000 !important;
        box-shadow: 4px 4px 0 #000000 !important;
        color: #111111 !important;
      }
      html.st-theme-memphis .st-btn, html.st-theme-memphis .st-pill {
        background: #FF71CE !important;
        color: #000000 !important;
        border: 2px solid #000000 !important;
        font-weight: 700 !important;
        box-shadow: 3px 3px 0 #6A7BB4 !important;
      }
      html.st-theme-memphis .st-btn[aria-pressed="true"], html.st-theme-memphis .st-pill[aria-pressed="true"], html.st-theme-memphis .st-seg-btn[aria-pressed="true"] {
        background: #86CCCA !important;
        color: #000000 !important;
      }

      /* 4. Anti-Polish / Raw */
      @keyframes st-jitter {
        0% { transform: translate(0, 0); }
        50% { transform: translate(1px, -1px); }
        100% { transform: translate(-1px, 1px); }
      }
      html.st-theme-raw #${HUD_ID}, html.st-theme-raw #${DRAWER_ID} {
        background: #FAFAF8 !important;
        color: #1A1A1A !important;
        border: 2px solid #1A1A1A !important;
        border-radius: 18px 6px 16px 8px / 8px 16px 6px 18px !important;
      }
      html.st-theme-raw .st-subcard {
        background: #FFFEF0 !important;
        border: 2px solid #1A1A1A !important;
        color: #4A4A4A !important;
      }
      html.st-theme-raw .st-btn, html.st-theme-raw .st-pill {
        background: #D4C4A8 !important;
        color: #1A1A1A !important;
        border: 2px solid #1A1A1A !important;
      }
      html.st-theme-raw .st-btn:hover, html.st-theme-raw .st-pill:hover {
        background: #C4A77D !important;
        animation: st-jitter 0.3s steps(2) infinite;
      }
      html.st-theme-raw .st-btn[aria-pressed="true"], html.st-theme-raw .st-pill[aria-pressed="true"], html.st-theme-raw .st-seg-btn[aria-pressed="true"] {
        background: #8B4513 !important;
        color: #FAFAF8 !important;
      }

      /* 5. Exaggerated Minimalism */
      html.st-theme-minimal #${HUD_ID}, html.st-theme-minimal #${DRAWER_ID} {
        background: #FFFFFF !important;
        color: #000000 !important;
        border: 2px solid #000000 !important;
        border-radius: 0 !important;
      }
      html.st-theme-minimal .st-subcard {
        background: #FFFFFF !important;
        border: 1px solid #000000 !important;
        border-radius: 0 !important;
        color: #000000 !important;
      }
      html.st-theme-minimal .st-btn, html.st-theme-minimal .st-pill {
        background: #FFFFFF !important;
        color: #000000 !important;
        border: 1px solid #000000 !important;
        border-radius: 0 !important;
        text-transform: uppercase !important;
        transition: none !important;
      }
      html.st-theme-minimal .st-btn:hover, html.st-theme-minimal .st-pill:hover,
      html.st-theme-minimal .st-btn[aria-pressed="true"], html.st-theme-minimal .st-pill[aria-pressed="true"], html.st-theme-minimal .st-seg-btn[aria-pressed="true"] {
        background: #000000 !important;
        color: #FFFFFF !important;
      }
      html.st-theme-minimal .st-btn:focus-visible, html.st-theme-minimal .st-pill:focus-visible {
        outline: 2px solid #FF0000 !important;
      }

      /* 6. Chromatic / RGB Split */
      @keyframes st-rgb {
        0%, 100% { text-shadow: -1.5px 0 #FF0000, 1.5px 0 #00FFFF; }
        95% { text-shadow: 2px 0 #FF0000, -2px 0 #00FFFF; }
      }
      html.st-theme-rgb #${HUD_ID}, html.st-theme-rgb #${DRAWER_ID} {
        background: #0A0A0A !important;
        color: #9CA3AF !important;
        border: 1px solid #FFFFFF !important;
        border-radius: 0 !important;
      }
      html.st-theme-rgb .st-subcard {
        background: #0A0A0A !important;
        border: 1px solid rgba(255,255,255,0.3) !important;
        border-radius: 0 !important;
      }
      html.st-theme-rgb .st-btn, html.st-theme-rgb .st-pill {
        background: transparent !important;
        color: #FFFFFF !important;
        border: 1px solid #FFFFFF !important;
        border-radius: 0 !important;
        text-shadow: -1px 0 #FF0000, 1px 0 #00FFFF !important;
        animation: st-rgb 3s steps(1) infinite;
      }
      html.st-theme-rgb .st-btn[aria-pressed="true"], html.st-theme-rgb .st-pill[aria-pressed="true"], html.st-theme-rgb .st-seg-btn[aria-pressed="true"] {
        background: #FFFFFF !important;
        color: #000000 !important;
        text-shadow: none !important;
      }

      @media (prefers-reduced-motion: reduce) {
        html * { animation: none !important; transition: none !important; }
      }

      html.st-mode-camouflage video.html5-main-video,
      html.st-mode-camouflage .ytp-caption-window-container {
        opacity: 0 !important;
        pointer-events: none !important;
      }

      #${HUD_ID}, #${HUD_ID} *,
      #${DRAWER_ID}, #${DRAWER_ID} * {
        box-sizing: border-box !important;
        font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      }

      /* Sleek Top Hover Toolbar */
      #${HUD_ID} {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        height: 34px;
        z-index: 2147483645;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        padding: 0 8px;
        background: rgba(9, 14, 28, 0.96);
        border-bottom: 1px solid rgba(148, 163, 184, 0.16);
        font-size: 11px;
        color: #e2e8f0;
        user-select: none;
        opacity: 0;
        transition: opacity 0.18s ease;
      }
      html.st-mode-browse #${HUD_ID},
      html.st-mode-camouflage #${HUD_ID},
      html.st-pin-bar #${HUD_ID},
      html.st-drawer-open #${HUD_ID},
      body:hover #${HUD_ID},
      #${HUD_ID}:hover,
      #${HUD_ID}:focus-within {
        opacity: 1;
      }

      .st-left {
        display: flex;
        align-items: center;
        gap: 4px;
        min-width: 0;
        flex: 1;
      }
      .st-drag {
        height: 24px;
        padding: 0 6px;
        display: inline-flex;
        align-items: center;
        gap: 5px;
        cursor: move;
        border-radius: 6px;
        color: #94a3b8;
        font-weight: 600;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        flex: 1;
        min-width: 24px;
      }
      .st-drag:hover {
        background: rgba(51, 65, 85, 0.45);
        color: #e2e8f0;
      }
      .st-dot-live {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #22c55e;
        flex-shrink: 0;
      }
      .st-brand-logo {
        width: 16px;
        height: 16px;
        border-radius: 4px;
        object-fit: cover;
        flex-shrink: 0;
        display: block;
      }

      .st-right {
        display: flex;
        align-items: center;
        gap: 4px;
        flex-shrink: 0;
      }

      /* Inline Hover Opacity Controller */
      .st-hover-op {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        background: rgba(30, 41, 59, 0.72);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 999px;
        padding: 2px 7px;
        height: 24px;
      }
      .st-hover-op input[type="range"] {
        width: 58px;
        min-width: 42px;
        accent-color: #38bdf8;
        cursor: pointer;
        margin: 0;
      }
      .st-hover-op-val {
        font-family: Consolas, monospace;
        font-size: 10px;
        color: #7dd3fc;
        min-width: 28px;
        text-align: right;
      }

      .st-btn {
        background: rgba(30, 41, 59, 0.75);
        color: #cbd5e1;
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 6px;
        min-width: 25px;
        height: 24px;
        padding: 0 6px;
        font-size: 11px;
        font-weight: 500;
        line-height: 1;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 4px;
        white-space: nowrap;
        transition: all 0.14s ease;
      }
      .st-btn:hover {
        background: rgba(51, 65, 85, 0.95);
        color: #ffffff;
        border-color: rgba(148, 163, 184, 0.45);
      }
      .st-btn[aria-pressed="true"], .st-btn.active {
        background: #2563eb;
        border-color: #60a5fa;
        color: #ffffff;
      }
      .st-btn.power {
        color: #fca5a5;
        border-color: rgba(239, 68, 68, 0.28);
      }
      .st-btn.power:hover {
        background: #dc2626;
        border-color: #f87171;
        color: #ffffff;
      }
      .st-btn:focus-visible,
      #${DRAWER_ID} button:focus-visible,
      #${DRAWER_ID} input:focus-visible {
        outline: 2px solid #60a5fa;
        outline-offset: 1px;
      }

      @media (max-width: 560px) {
        .st-hide-md { display: none !important; }
      }
      @media (max-width: 390px) {
        .st-hover-op input[type="range"] { display: none !important; }
        .st-hover-op { padding: 2px 6px; }
      }
      @media (max-width: 310px) {
        .st-hide-sm { display: none !important; }
        #${HUD_ID} { padding: 0 5px; gap: 3px; }
        .st-btn { min-width: 22px; height: 22px; padding: 0 4px; font-size: 10px; }
        .st-hover-op { height: 22px; padding: 1px 5px; }
      }

      /* Redesigned Glassmorphic Settings & Dim Panel */
      #${DRAWER_ID} {
        position: fixed;
        top: 38px;
        left: 6px;
        right: 6px;
        width: auto;
        max-width: 318px;
        margin-left: auto;
        max-height: calc(100vh - 44px);
        overflow-y: auto;
        overflow-x: hidden;
        z-index: 2147483646;
        background: rgba(11, 17, 32, 0.98);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 12px;
        padding: 12px;
        color: #e2e8f0;
        font-size: 11px;
        display: none;
        flex-direction: column;
        gap: 10px;
        box-shadow: 0 18px 42px rgba(0, 0, 0, 0.65);
      }
      #${DRAWER_ID}::-webkit-scrollbar { width: 5px; }
      #${DRAWER_ID}::-webkit-scrollbar-thumb { background: #334155; border-radius: 999px; }
      html.st-drawer-open #${DRAWER_ID} {
        display: flex;
      }

      .st-card-hdr {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
      }
      .st-card-title {
        font-size: 13px;
        font-weight: 600;
        color: #f8fafc;
        display: flex;
        align-items: center;
        gap: 6px;
      }
      .st-badge-pill {
        font-size: 10px;
        padding: 2px 7px;
        border-radius: 999px;
        background: rgba(34, 197, 94, 0.14);
        color: #86efac;
        border: 1px solid rgba(34, 197, 94, 0.35);
      }
      .st-subcard {
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid rgba(51, 65, 85, 0.85);
        border-radius: 9px;
        padding: 9px;
        display: flex;
        flex-direction: column;
        gap: 7px;
      }
      .st-sec-title {
        font-size: 10px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
      }

      /* Segmented Control */
      .st-seg {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 3px;
        background: #020617;
        border: 1px solid #1e293b;
        border-radius: 8px;
        padding: 3px;
      }
      .st-seg-btn {
        background: transparent;
        color: #94a3b8;
        border: none;
        border-radius: 6px;
        height: 26px;
        font-size: 11px;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.15s ease;
      }
      .st-seg-btn:hover { color: #e2e8f0; }
      .st-seg-btn[aria-pressed="true"] {
        background: #2563eb;
        color: #ffffff;
        box-shadow: 0 2px 8px rgba(37, 99, 235, 0.35);
      }

      /* Modern Toggle Switch Rows */
      .st-switch-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 6px;
      }
      @media (max-width: 260px) {
        .st-switch-grid { grid-template-columns: 1fr; }
      }
      .st-switch-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        background: rgba(30, 41, 59, 0.55);
        border: 1px solid rgba(51, 65, 85, 0.8);
        border-radius: 8px;
        padding: 6px 8px;
        cursor: pointer;
        color: #e2e8f0;
        font-size: 11px;
        text-align: left;
      }
      .st-switch-row:hover {
        background: rgba(51, 65, 85, 0.6);
      }
      .st-switch-track {
        width: 30px;
        height: 17px;
        border-radius: 999px;
        background: #334155;
        position: relative;
        flex-shrink: 0;
        transition: background 0.16s ease;
      }
      .st-switch-track::after {
        content: "";
        position: absolute;
        top: 2px;
        left: 2px;
        width: 13px;
        height: 13px;
        border-radius: 50%;
        background: #e2e8f0;
        transition: transform 0.16s ease;
      }
      .st-switch-row[aria-pressed="true"] {
        border-color: rgba(59, 130, 246, 0.55);
        background: rgba(30, 58, 138, 0.35);
      }
      .st-switch-row[aria-pressed="true"] .st-switch-track {
        background: #3b82f6;
      }
      .st-switch-row[aria-pressed="true"] .st-switch-track::after {
        transform: translateX(13px);
        background: #ffffff;
      }

      /* Sliders */
      .st-slider-block {
        display: flex;
        flex-direction: column;
        gap: 3px;
        transition: opacity 0.15s ease;
      }
      .st-slider-block.muted { opacity: 0.52; }
      .st-slider-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 11px;
        color: #cbd5e1;
      }
      .st-slider-val {
        color: #7dd3fc;
        font-family: Consolas, monospace;
        font-size: 11px;
      }
      .st-range {
        width: 100%;
        min-width: 40px;
        accent-color: #3b82f6;
        cursor: pointer;
        margin: 0;
      }

      .st-row {
        display: flex;
        align-items: center;
        gap: 5px;
        flex-wrap: wrap;
      }
      .st-pill {
        flex: 1 1 auto;
        min-width: 42px;
        height: 26px;
        background: #1e293b;
        color: #e2e8f0;
        border: 1px solid #334155;
        border-radius: 6px;
        padding: 0 7px;
        font-size: 11px;
        cursor: pointer;
      }
      .st-pill:hover { background: #334155; }
      .st-pill[aria-pressed="true"], .st-pill.active {
        background: #2563eb;
        border-color: #60a5fa;
        color: #fff;
      }
      .st-pill.danger {
        background: rgba(127, 29, 29, 0.55);
        border-color: rgba(239, 68, 68, 0.45);
        color: #fecaca;
      }
      .st-pill.danger:hover {
        background: #dc2626;
        color: #fff;
      }

      .st-search-form {
        display: flex;
        gap: 5px;
      }
      .st-search-input {
        flex: 1;
        min-width: 0;
        background: #020617;
        color: #f8fafc;
        border: 1px solid #334155;
        border-radius: 7px;
        padding: 6px 8px;
        font-size: 11px;
      }
      .st-search-input:focus { border-color: #3b82f6; outline: none; }

      .st-kbd-note {
        font-size: 10px;
        color: #64748b;
        line-height: 1.45;
      }

      /* 8-direction border resizers */
      #${RESIZERS_ID} .st-edge {
        position: fixed;
        z-index: 2147483647;
        background: rgba(0, 0, 0, 0.001);
        touch-action: none;
      }
      #${RESIZERS_ID} .st-e-t { top: 0; left: 14px; right: 14px; height: 6px; cursor: ns-resize; }
      #${RESIZERS_ID} .st-e-b { bottom: 0; left: 14px; right: 14px; height: 7px; cursor: ns-resize; }
      #${RESIZERS_ID} .st-e-l { left: 0; top: 14px; bottom: 14px; width: 7px; cursor: ew-resize; }
      #${RESIZERS_ID} .st-e-r { right: 0; top: 14px; bottom: 14px; width: 7px; cursor: ew-resize; }
      #${RESIZERS_ID} .st-e-nw { top: 0; left: 0; width: 14px; height: 14px; cursor: nwse-resize; }
      #${RESIZERS_ID} .st-e-ne { top: 0; right: 0; width: 14px; height: 14px; cursor: nesw-resize; }
      #${RESIZERS_ID} .st-e-sw { bottom: 0; left: 0; width: 14px; height: 14px; cursor: nesw-resize; }
      #${RESIZERS_ID} .st-e-se { bottom: 0; right: 0; width: 14px; height: 14px; cursor: nwse-resize; }

      /* Terminal Camouflage Overlay */
      #${CAMO_ID} {
        position: fixed;
        inset: 34px 0 0 0;
        z-index: 2147483640;
        background: #0b1120;
        color: #cbd5e1;
        font-family: Consolas, "Cascadia Mono", monospace;
        font-size: 11px;
        line-height: 1.45;
        padding: 10px;
        display: none;
        flex-direction: column;
        overflow: hidden;
      }
      html.st-mode-camouflage #${CAMO_ID} { display: flex; }
      .st-camo-hdr {
        color: #38bdf8;
        font-weight: 600;
        border-bottom: 1px solid #1e293b;
        padding-bottom: 4px;
        margin-bottom: 6px;
        font-size: 10px;
      }
      #${CAPTION_LOG_ID} {
        flex: 1;
        overflow-y: auto;
        display: flex;
        flex-direction: column;
        gap: 3px;
      }
      .st-log-line { word-break: break-word; }
      .st-log-ts { color: #22c55e; margin-right: 6px; }
    `;
    (document.head || document.documentElement).appendChild(style);
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function mkSvg(pathList, size = 13) {
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("width", String(size));
    svg.setAttribute("height", String(size));
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "2");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.style.display = "block";
    for (const d of pathList) {
      const p = document.createElementNS(SVG_NS, "path");
      p.setAttribute("d", d);
      svg.appendChild(p);
    }
    return svg;
  }

  function mkBtn(content, ariaLabel, className, onClick) {
    const b = el("button", className || "st-btn");
    b.type = "button";
    b.setAttribute("aria-label", ariaLabel);
    b.title = ariaLabel;
    if (typeof content === "string") {
      b.textContent = content;
    } else if (content) {
      b.appendChild(content);
    }
    b.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      onClick(b);
    });
    return b;
  }

  function mkSwitch(label, ariaLabel, onClick) {
    const btn = el("button", "st-switch-row");
    btn.type = "button";
    btn.setAttribute("aria-label", ariaLabel);
    btn.setAttribute("aria-pressed", "false");
    const txt = el("span", "", label);
    const track = el("span", "st-switch-track");
    btn.appendChild(txt);
    btn.appendChild(track);
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      onClick(btn);
    });
    return btn;
  }

  let opTimer = null;
  function sendOpacityThrottled(val) {
    if (opTimer) clearTimeout(opTimer);
    opTimer = setTimeout(() => {
      window.pywebview?.api?.set_opacity(val);
    }, 25);
  }

  let dimTimer = null;
  function sendDimOpacityThrottled(val) {
    if (dimTimer) clearTimeout(dimTimer);
    dimTimer = setTimeout(() => {
      window.pywebview?.api?.set_dim_opacity(val);
    }, 25);
  }

  // 2. Top Hover Toolbar (with live inline hover opacity + Minimize Badge + Shutdown)
  const LOGO_URI = __LOGO_DATA_URI__;
  function mkLogoImg(px) {
    if (!LOGO_URI) return null;
    const img = el("img", "st-brand-logo");
    img.src = LOGO_URI;
    img.alt = "Stream Society";
    img.style.width = px + "px";
    img.style.height = px + "px";
    img.addEventListener("error", () => { img.style.display = "none"; });
    return img;
  }

  const hud = el("div");
  hud.id = HUD_ID;
  hud.setAttribute("role", "toolbar");
  hud.setAttribute("aria-label", "Stream Society Player and Accessibility Controls");

  const left = el("div", "st-left");
  const btnBack = mkBtn(mkSvg(["M15 18l-6-6 6-6"]), "Back", "st-btn st-hide-sm", () => history.back());
  const btnHome = mkBtn(mkSvg(["M3 10.5L12 3l9 7.5", "M5 9.5V21h14V9.5"]), "YouTube Home", "st-btn st-hide-sm", () => window.pywebview?.api?.open_youtube_home());
  const drag = el("div", "st-drag");
  drag.title = "Drag to move window • Scroll mouse wheel to adjust opacity";
  const dragLogo = mkLogoImg(16);
  if (dragLogo) drag.appendChild(dragLogo);
  drag.appendChild(el("span", "st-dot-live"));
  drag.appendChild(el("span", "", "Stream Society"));
  drag.addEventListener("mousedown", (e) => {
    e.preventDefault();
    window.pywebview?.api?.start_drag();
  });
  left.appendChild(btnBack);
  left.appendChild(btnHome);
  left.appendChild(drag);

  // Scroll wheel anywhere on top toolbar smoothly changes opacity
  hud.addEventListener("wheel", (e) => {
    e.preventDefault();
    const delta = e.deltaY < 0 ? 0.05 : -0.05;
    window.pywebview?.api?.step_opacity(delta);
  }, { passive: false });

  const right = el("div", "st-right");

  // Inline Hover Opacity Controller
  const hoverOpBox = el("div", "st-hover-op");
  hoverOpBox.title = "Hover Opacity (scroll or slide)";
  const inlineOpRange = el("input");
  inlineOpRange.type = "range";
  inlineOpRange.min = "15";
  inlineOpRange.max = "100";
  inlineOpRange.step = "5";
  inlineOpRange.setAttribute("aria-label", "Hover Opacity");
  const inlineOpVal = el("span", "st-hover-op-val", "85%");
  inlineOpRange.addEventListener("input", () => {
    const pct = Number(inlineOpRange.value);
    inlineOpVal.textContent = pct + "%";
    opRange.value = String(pct);
    opVal.textContent = pct + "%";
    sendOpacityThrottled(pct / 100);
  });
  hoverOpBox.appendChild(inlineOpRange);
  hoverOpBox.appendChild(inlineOpVal);

  const btnPlay = mkBtn("▶", "Play or Pause (Space)", "st-btn", () => {
    const v = getVideoEl();
    if (v) {
      if (v.paused) {
        window.__stealthUserPaused = false;
        v.play().catch(() => {});
      } else {
        window.__stealthUserPaused = true;
        v.pause();
      }
      refreshDynamicLabels();
    }
  });

  const btnCC = mkBtn("CC", "Toggle Captions (C)", "st-btn st-hide-sm", () => {
    setCaptions();
    setTimeout(refreshDynamicLabels, 120);
  });

  const btnMode = mkBtn("Full YT", "Toggle Full YouTube / Mini Video (Ctrl+Alt+Y)", "st-btn", () => {
    window.pywebview?.api?.toggle_browse_mode();
  });

  const btnDrawer = mkBtn(mkSvg(["M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z", "M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"]), "Settings and Auto-Dim Menu (Alt+A)", "st-btn", () => {
    toggleDrawer();
  });
  btnDrawer.setAttribute("aria-expanded", "false");

  const btnMinBadge = mkBtn(mkSvg(["M5 12h14"]), "Minimize to Corner Badge (Ctrl+Alt+-)", "st-btn", () => {
    window.pywebview?.api?.minimize_to_badge();
  });

  const btnShutdown = mkBtn(mkSvg(["M18.36 6.64a9 9 0 1 1-12.73 0", "M12 2v10"]), "Shutdown Stream Society", "st-btn power", () => {
    window.pywebview?.api?.quit_app();
  });

  right.appendChild(hoverOpBox);
  right.appendChild(btnPlay);
  right.appendChild(btnCC);
  right.appendChild(btnMode);
  right.appendChild(btnDrawer);
  right.appendChild(btnMinBadge);
  right.appendChild(btnShutdown);

  hud.appendChild(left);
  hud.appendChild(right);
  document.documentElement.appendChild(hud);

  // 3. Redesigned Settings, Auto-Dim & Accessibility Card
  const drawer = el("div");
  drawer.id = DRAWER_ID;
  drawer.setAttribute("role", "dialog");
  drawer.setAttribute("aria-label", "Stream Society Settings and Auto-Dim Controls");

  // Header
  const cardHdr = el("div", "st-card-hdr");
  const titleWrap = el("div", "st-card-title");
  const hdrLogo = mkLogoImg(18);
  if (hdrLogo) titleWrap.appendChild(hdrLogo);
  titleWrap.appendChild(el("span", "", "Stream Society"));
  const statusPill = el("span", "st-badge-pill", "Active");
  titleWrap.appendChild(statusPill);
  const closeDrawerBtn = mkBtn("×", "Close Settings", "st-btn", () => toggleDrawer(false));
  cardHdr.appendChild(titleWrap);
  cardHdr.appendChild(closeDrawerBtn);
  drawer.appendChild(cardHdr);

  // Search / URL
  const searchForm = el("form", "st-search-form");
  const searchInput = el("input", "st-search-input");
  searchInput.type = "text";
  searchInput.placeholder = "Search YouTube or paste URL...";
  searchInput.setAttribute("aria-label", "Search YouTube or paste URL");
  const searchGo = el("button", "st-btn", "Go");
  searchGo.type = "submit";
  searchForm.appendChild(searchInput);
  searchForm.appendChild(searchGo);
  searchForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const val = searchInput.value.trim();
    if (!val) return;
    if (val.includes("youtube.com") || val.includes("youtu.be") || /^[A-Za-z0-9_-]{11}$/.test(val)) {
      window.pywebview?.api?.load_youtube_url(val);
    } else {
      window.pywebview?.api?.search_youtube(val);
    }
    toggleDrawer(false);
  });
  drawer.appendChild(searchForm);

  // Opacity & Auto-Dim Subcard
  const opCard = el("div", "st-subcard");
  opCard.appendChild(el("div", "st-sec-title", "Opacity & Auto-Dim"));

  const opBlock = el("div", "st-slider-block");
  const opTop = el("div", "st-slider-top");
  opTop.appendChild(el("span", "", "Hover Opacity"));
  const opVal = el("span", "st-slider-val", "85%");
  opTop.appendChild(opVal);
  const opRange = el("input", "st-range");
  opRange.type = "range";
  opRange.min = "15";
  opRange.max = "100";
  opRange.step = "5";
  opRange.setAttribute("aria-label", "Hover Opacity");
  opRange.addEventListener("input", () => {
    const pct = Number(opRange.value);
    opVal.textContent = pct + "%";
    inlineOpRange.value = String(pct);
    inlineOpVal.textContent = pct + "%";
    sendOpacityThrottled(pct / 100);
  });
  opBlock.appendChild(opTop);
  opBlock.appendChild(opRange);
  opCard.appendChild(opBlock);

  const swAutoDim = mkSwitch("Auto-Dim when cursor leaves", "Toggle Auto-Dim (Ctrl+Alt+D)", () => window.pywebview?.api?.toggle_auto_dim());
  opCard.appendChild(swAutoDim);

  const dimBlock = el("div", "st-slider-block");
  const dimTop = el("div", "st-slider-top");
  dimTop.appendChild(el("span", "", "Idle Dimmed Opacity"));
  const dimVal = el("span", "st-slider-val", "22%");
  dimTop.appendChild(dimVal);
  const dimRange = el("input", "st-range");
  dimRange.type = "range";
  dimRange.min = "10";
  dimRange.max = "65";
  dimRange.step = "5";
  dimRange.setAttribute("aria-label", "Idle Dimmed Opacity");
  dimRange.addEventListener("input", () => {
    const pct = Number(dimRange.value);
    dimVal.textContent = pct + "%";
    sendDimOpacityThrottled(pct / 100);
  });
  dimBlock.appendChild(dimTop);
  dimBlock.appendChild(dimRange);
  opCard.appendChild(dimBlock);
  drawer.appendChild(opCard);

  // Stealth & Accessibility Toggles
  // Stealth & Accessibility Toggles removed for minimal UI

  // Prebuilt Transparent, Glass & Design Themes
  const themeCard = el("div", "st-subcard");
  themeCard.appendChild(el("div", "st-sec-title", "Themes"));
  const themeRow = el("div", "st-row");
  const themeDefs = [
    ["glass-dark", "Dark Glass", "Semi-Transparent Dark Glass (78%)"],
    ["glass-light", "Frost", "Light Frosted Glass (82%)"],
    ["glass-smoke", "Smoke", "Smoky Transparent (68%)"],
    ["glass-clear", "Mist", "Ultra-Transparent (55%)"],
    ["solid", "Solid", "Non-Transparent Solid (100%)"],
    ["neumorphism", "Neumorph", "Soft Extruded Neumorphism"],
    ["vaporwave", "Vapor", "80s Sunset Vaporwave"],
    ["memphis", "Memphis", "Bold Geometric Memphis"],
    ["raw", "Raw", "Hand-Drawn Anti-Polish"],
    ["minimal", "Minimal", "Exaggerated Minimalism"],
    ["rgb", "RGB", "Chromatic RGB Split"]
  ];
  const themeBtns = {};
  for (const [key, label, tip] of themeDefs) {
    const b = mkBtn(label, tip, "st-pill", () => window.pywebview?.api?.set_theme(key));
    themeBtns[key] = b;
    themeRow.appendChild(b);
  }
  themeCard.appendChild(themeRow);
  drawer.appendChild(themeCard);

  // Playback & Accessibility Subcard
  const pbCard = el("div", "st-subcard");
  pbCard.appendChild(el("div", "st-sec-title", "Playback & Accessibility"));
  const pbRow = el("div", "st-row");
  pbRow.appendChild(mkBtn("-10s", "Rewind 10s (J)", "st-pill", () => {
    const v = getVideoEl();
    if (v) v.currentTime = Math.max(0, v.currentTime - 10);
  }));
  const dPlay = mkBtn("Play", "Play or Pause (Space)", "st-pill", () => btnPlay.click());
  pbRow.appendChild(dPlay);
  pbRow.appendChild(mkBtn("+10s", "Forward 10s (L)", "st-pill", () => {
    const v = getVideoEl();
    if (v) v.currentTime = v.currentTime + 10;
  }));
  const dCC = mkBtn("CC", "Captions (C)", "st-pill", () => btnCC.click());
  pbRow.appendChild(dCC);
  const speeds = [0.75, 1, 1.25, 1.5, 2];
  const dSpeed = mkBtn("1x", "Cycle Playback Speed", "st-pill", () => {
    const v = getVideoEl();
    if (!v) return;
    const idx = speeds.indexOf(v.playbackRate);
    v.playbackRate = speeds[(idx + 1) % speeds.length];
    refreshDynamicLabels();
  });
  pbRow.appendChild(dSpeed);
  pbCard.appendChild(pbRow);

  const volBlock = el("div", "st-slider-block");
  const volTop = el("div", "st-slider-top");
  const volMuteBtn = mkBtn("Volume (M)", "Mute or Unmute (M)", "st-btn", () => {
    const v = getVideoEl();
    if (v) { v.muted = !v.muted; refreshDynamicLabels(); }
  });
  const volVal = el("span", "st-slider-val", "100%");
  volTop.appendChild(volMuteBtn);
  volTop.appendChild(volVal);
  const volRange = el("input", "st-range");
  volRange.type = "range";
  volRange.min = "0";
  volRange.max = "100";
  volRange.step = "5";
  volRange.setAttribute("aria-label", "Volume");
  volRange.addEventListener("input", () => {
    const v = getVideoEl();
    const pct = Number(volRange.value);
    volVal.textContent = pct + "%";
    if (v) {
      v.volume = pct / 100;
      v.muted = pct === 0;
    }
    refreshDynamicLabels();
  });
  volBlock.appendChild(volTop);
  volBlock.appendChild(volRange);
  pbCard.appendChild(volBlock);

  const a11yRow = el("div", "st-row");
  const hcBtn = mkBtn("High Contrast", "Toggle High Contrast UI", "st-pill", () => {
    const on = document.documentElement.classList.toggle("st-high-contrast");
    hcBtn.setAttribute("aria-pressed", on ? "true" : "false");
  });
  const scales = [1, 1.15, 1.3, 0.9];
  let scaleIdx = 0;
  const zoomBtn = mkBtn("UI 100%", "Cycle Accessibility UI Scale", "st-pill", () => {
    scaleIdx = (scaleIdx + 1) % scales.length;
    const sc = scales[scaleIdx];
    drawer.style.zoom = String(sc);
    hud.style.zoom = String(sc);
    zoomBtn.textContent = "UI " + Math.round(sc * 100) + "%";
  });
  a11yRow.appendChild(hcBtn);
  a11yRow.appendChild(zoomBtn);
  pbCard.appendChild(a11yRow);

  drawer.appendChild(pbCard);

  // Window Size, Corner Snap & Actions Subcard
  const winCard = el("div", "st-subcard");
  winCard.appendChild(el("div", "st-sec-title", "Size, Corner & Power"));
  const szRow = el("div", "st-row");
  szRow.appendChild(mkBtn("Micro", "Resize to Micro (192x108)", "st-pill", () => window.pywebview?.api?.apply_size_preset("micro")));
  szRow.appendChild(mkBtn("Mini", "Resize to Mini (280x158)", "st-pill", () => window.pywebview?.api?.apply_size_preset("mini")));
  szRow.appendChild(mkBtn("Browse", "Resize to Browse (760x520)", "st-pill", () => window.pywebview?.api?.apply_size_preset("browse")));
  szRow.appendChild(mkBtn("Last Size", "Restore Last Open Size (Ctrl+Alt+R)", "st-pill", () => window.pywebview?.api?.restore_last_size()));
  winCard.appendChild(szRow);

  const snapRow = el("div", "st-row");
  snapRow.appendChild(mkBtn("↘ Clock", "Snap Bottom-Right", "st-pill", () => window.pywebview?.api?.snap_corner("bottom_right")));
  snapRow.appendChild(mkBtn("↙", "Snap Bottom-Left", "st-pill", () => window.pywebview?.api?.snap_corner("bottom_left")));
  snapRow.appendChild(mkBtn("↗", "Snap Top-Right", "st-pill", () => window.pywebview?.api?.snap_corner("top_right")));
  snapRow.appendChild(mkBtn("↖", "Snap Top-Left", "st-pill", () => window.pywebview?.api?.snap_corner("top_left")));
  winCard.appendChild(snapRow);

  winCard.appendChild(el("div", "st-sec-title", "Zero-Key Hot Corner (Instant Minimize/Restore)"));
  const hcRow = el("div", "st-row");
  const hcBtns = {};
  for (const [key, label] of [["top_left", "↖ Top-Left"], ["top_right", "↗ Top-Right"], ["bottom_left", "↙ Bot-Left"], ["off", "Off"]]) {
    const b = mkBtn(label, "Hot Corner: " + label, "st-pill", () => window.pywebview?.api?.set_hot_corner(key));
    hcBtns[key] = b;
    hcRow.appendChild(b);
  }
  winCard.appendChild(hcRow);

  const actRow = el("div", "st-row");
  actRow.appendChild(mkBtn("Minimize Badge", "Minimize to Corner Badge (Ctrl+Alt+-)", "st-pill", () => window.pywebview?.api?.minimize_to_badge()));
  actRow.appendChild(mkBtn("Boss Hide", "Boss Hide (Ctrl+Alt+H)", "st-pill", () => window.pywebview?.api?.toggle_hide()));
  actRow.appendChild(mkBtn("⏻ Shutdown", "Shutdown Stream Society", "st-pill danger", () => window.pywebview?.api?.quit_app()));
  winCard.appendChild(actRow);

  winCard.appendChild(el("div", "st-kbd-note", "Shortcuts: Alt+` Minimize/Maximize • Ctrl+Alt+R Last Size • Ctrl+Alt+Y Mini/YT • Ctrl+Alt+H Boss Hide"));
  drawer.appendChild(winCard);

  // About & Support Footer Card
  const aboutCard = el("div", "st-subcard");
  aboutCard.appendChild(el("div", "st-sec-title", "About & Support"));
  const aboutHead = el("div", "");
  aboutHead.style.display = "flex";
  aboutHead.style.alignItems = "center";
  aboutHead.style.gap = "8px";
  const aboutLogo = mkLogoImg(24);
  if (aboutLogo) aboutHead.appendChild(aboutLogo);
  const aboutMeta = el("div", "st-kbd-note", "Stream Society v" + (INITIAL_STATE.app_version || "1.0.2") + " • Built by Devendra Kumar");
  aboutHead.appendChild(aboutMeta);
  aboutCard.appendChild(aboutHead);
  const aboutRow = el("div", "st-row");
  const coffeeBtn = mkBtn("☕ Buy Me a Coffee", "Support Devendra Kumar on Buy Me a Coffee", "st-pill", () => {
    if (window.pywebview?.api?.open_support_url) {
      window.pywebview.api.open_support_url();
    } else {
      fetch("http://127.0.0.1:48621/control", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "open_support" })
      }).catch(() => {});
    }
  });
  aboutRow.appendChild(coffeeBtn);
  aboutCard.appendChild(aboutRow);
  drawer.appendChild(aboutCard);

  document.documentElement.appendChild(drawer);

  function toggleDrawer(force) {
    const isOpen = document.documentElement.classList.contains("st-drawer-open");
    const next = force === undefined ? !isOpen : Boolean(force);
    document.documentElement.classList.toggle("st-drawer-open", next);
    btnDrawer.setAttribute("aria-expanded", next ? "true" : "false");
    btnDrawer.classList.toggle("active", next);
    if (next) refreshDynamicLabels();
  }

  // 4. 8-Direction Edge Resizers
  const resizers = el("div");
  resizers.id = RESIZERS_ID;
  const edgeNames = [
    ["t", "st-edge st-e-t"],
    ["b", "st-edge st-e-b"],
    ["l", "st-edge st-e-l"],
    ["r", "st-edge st-e-r"],
    ["nw", "st-edge st-e-nw"],
    ["ne", "st-edge st-e-ne"],
    ["sw", "st-edge st-e-sw"],
    ["se", "st-edge st-e-se"]
  ];
  for (const [edge, cls] of edgeNames) {
    const h = el("div", cls);
    h.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      e.stopPropagation();
      window.pywebview?.api?.start_edge_resize(edge);
    });
    resizers.appendChild(h);
  }
  document.documentElement.appendChild(resizers);

  // 5. Terminal Camouflage Overlay
  const camo = el("div");
  camo.id = CAMO_ID;
  camo.appendChild(el("div", "st-camo-hdr", "worker-telemetry@prod:~$ tail -f /var/log/sync-stream.log"));
  const capLog = el("div");
  capLog.id = CAPTION_LOG_ID;
  camo.appendChild(capLog);
  document.documentElement.appendChild(camo);

  let lastCaption = "";
  function appendLogLine(text) {
    const line = el("div", "st-log-line");
    line.appendChild(el("span", "st-log-ts", "[" + new Date().toTimeString().slice(0, 8) + "]"));
    line.appendChild(el("span", "", text));
    capLog.appendChild(line);
    while (capLog.children.length > 45) capLog.removeChild(capLog.firstChild);
    capLog.scrollTop = capLog.scrollHeight;
  }
  appendLogLine("INFO stream-agent attached; heartbeat OK");

  function refreshDynamicLabels() {
    const v = getVideoEl();
    const paused = v ? v.paused : true;
    const muted = v ? (v.muted || v.volume === 0) : false;
    const ccOn = isCaptionsOn();
    const rate = v ? v.playbackRate : 1;

    btnPlay.textContent = paused ? "▶" : "⏸";
    btnPlay.setAttribute("aria-pressed", paused ? "false" : "true");
    dPlay.setAttribute("aria-pressed", paused ? "false" : "true");
    dPlay.textContent = paused ? "Play" : "Pause";

    statusPill.textContent = state.auto_dim ? "Auto-Dim" : (paused ? "Paused" : "Active");
    btnCC.setAttribute("aria-pressed", ccOn ? "true" : "false");
    dCC.setAttribute("aria-pressed", ccOn ? "true" : "false");
    dSpeed.textContent = rate + "x";

    if (v && !muted) {
      const pct = Math.round(v.volume * 100);
      volRange.value = String(pct);
      volVal.textContent = pct + "%";
    } else if (muted) {
      volRange.value = "0";
      volVal.textContent = "0%";
    }
  }

  let lastEffectiveMode = null;
  function applyLayoutClasses() {
    const root = document.documentElement;
    const eff = effectiveMode();
    const switchedToBrowse = eff === "browse" && lastEffectiveMode !== "browse";
    lastEffectiveMode = eff;
    root.classList.remove("st-mode-video", "st-mode-browse", "st-mode-camouflage");
    root.classList.add("st-mode-" + eff);
    if (switchedToBrowse) window.scrollTo(0, 0);

    root.classList.toggle("st-calm-theme", Boolean(state.calm_theme));
    root.classList.toggle("st-large-captions", Boolean(state.large_captions));
    root.classList.toggle("st-pin-bar", Boolean(state.pin_bar));

    const th = state.theme || "glass-dark";
    for (const k of Object.keys(themeBtns)) {
      root.classList.remove("st-theme-" + k);
      themeBtns[k].setAttribute("aria-pressed", th === k ? "true" : "false");
    }
    root.classList.add("st-theme-" + th);

    const hc = state.hot_corner || "top_left";
    for (const k of Object.keys(hcBtns)) {
      hcBtns[k].setAttribute("aria-pressed", hc === k ? "true" : "false");
    }

    btnMode.textContent = eff === "browse" ? "Mini" : "Full YT";
    btnMode.setAttribute("aria-pressed", eff === "browse" ? "true" : "false");

    swAutoDim.setAttribute("aria-pressed", state.auto_dim ? "true" : "false");
    dimBlock.classList.toggle("muted", !state.auto_dim);

    const opPct = Math.round((state.opacity ?? 0.85) * 100);
    opRange.value = String(opPct);
    opVal.textContent = opPct + "%";
    inlineOpRange.value = String(opPct);
    inlineOpVal.textContent = opPct + "%";

    const dimPct = Math.round((state.dim_opacity ?? 0.22) * 100);
    dimRange.value = String(dimPct);
    dimVal.textContent = dimPct + "%";

    if (eff === "camouflage") setCaptions(true);
    window.dispatchEvent(new Event("resize"));
    refreshDynamicLabels();
  }

  window.__stealthSyncState = (next) => {
    state = { ...state, ...(next || {}) };
    applyLayoutClasses();
  };

  window.__stealthSetCamo = (enable) => {
    state.view_mode = enable ? "camouflage" : "video";
    applyLayoutClasses();
  };

  applyLayoutClasses();

  let lastSpaceTs = 0;
  let singleSpaceTimer = null;

  window.addEventListener("keydown", (e) => {
    if (e.altKey && (e.key === "a" || e.key === "A")) {
      e.preventDefault();
      toggleDrawer();
      return;
    }
    if (e.key === "Escape" && document.documentElement.classList.contains("st-drawer-open")) {
      e.preventDefault();
      toggleDrawer(false);
      return;
    }
    const active = document.activeElement;
    const typing = active && (active.tagName === "INPUT" || active.tagName === "TEXTAREA" || active.isContentEditable);
    if (typing) return;

    const v = getVideoEl();
    if (e.key === " " && !e.ctrlKey && !e.altKey) {
      e.preventDefault();
      e.stopPropagation();
      const now = Date.now();
      if (now - lastSpaceTs <= 360) {
        lastSpaceTs = 0;
        if (singleSpaceTimer) { clearTimeout(singleSpaceTimer); singleSpaceTimer = null; }
        window.pywebview?.api?.toggle_minimize_badge();
        return;
      }
      lastSpaceTs = now;
      if (singleSpaceTimer) clearTimeout(singleSpaceTimer);
      singleSpaceTimer = setTimeout(() => {
        singleSpaceTimer = null;
        if (v) btnPlay.click();
      }, 360);
      return;
    }
    if (e.key === "k" || e.key === "K") {
      if (v) { e.preventDefault(); btnPlay.click(); }
    } else if (e.key === "c" || e.key === "C") {
      e.preventDefault(); btnCC.click();
    } else if (e.key === "m" || e.key === "M") {
      if (v) { e.preventDefault(); v.muted = !v.muted; refreshDynamicLabels(); }
    } else if (e.key === "f" || e.key === "F") {
      e.preventDefault(); btnMode.click();
    } else if (e.key === "j" || e.key === "J") {
      if (v) { e.preventDefault(); v.currentTime = Math.max(0, v.currentTime - 10); }
    } else if (e.key === "l" || e.key === "L") {
      if (v) { e.preventDefault(); v.currentTime = v.currentTime + 10; }
    } else if (e.key === "ArrowLeft" && !e.altKey && !e.ctrlKey) {
      if (v) { e.preventDefault(); v.currentTime = Math.max(0, v.currentTime - 5); }
    } else if (e.key === "ArrowRight" && !e.altKey && !e.ctrlKey) {
      if (v) { e.preventDefault(); v.currentTime = v.currentTime + 5; }
    } else if (e.key === "ArrowUp" && !e.altKey && !e.ctrlKey) {
      if (v) { e.preventDefault(); v.muted = false; v.volume = Math.min(1, v.volume + 0.1); refreshDynamicLabels(); }
    } else if (e.key === "ArrowDown" && !e.altKey && !e.ctrlKey) {
      if (v) { e.preventDefault(); v.volume = Math.max(0, v.volume - 0.1); refreshDynamicLabels(); }
    }
  }, true);

  window.addEventListener("yt-navigate-finish", () => {
    applyLayoutClasses();
  });

  let seekApplied = false;
  let initialPlayAttempted = false;
  const targetStart = Number(INITIAL_START) || 0;
  setInterval(() => {
    const v = getVideoEl();
    if (v) {
      if (!seekApplied && targetStart > 0 && v.readyState >= 1) {
        if (Math.abs(v.currentTime - targetStart) > 3) v.currentTime = targetStart;
        seekApplied = true;
      }
      if (!initialPlayAttempted && v.readyState >= 2) {
        initialPlayAttempted = true;
        if (v.paused && !window.__stealthUserPaused && isWatchPage()) {
          v.play().catch(() => {});
        }
        refreshDynamicLabels();
      }
    }
    if (isWatchPage()) {
      const skip = document.querySelector(".ytp-skip-ad-button, .ytp-ad-skip-button, .ytp-ad-skip-button-modern");
      if (skip) skip.click();
    }
    if (effectiveMode() === "camouflage") {
      const segs = Array.from(document.querySelectorAll(".ytp-caption-segment"))
        .map((s) => (s.textContent || "").trim())
        .filter(Boolean);
      const joined = segs.join(" ").trim();
      if (joined && joined !== lastCaption) {
        lastCaption = joined;
        appendLogLine("STREAM " + joined);
      }
    }
  }, 850);

  window.pywebview?.api?.notify_injected?.();
})();
"""


STANDBY_HTML = STANDBY_HTML.replace(
    "__STANDBY_LOGO_TAG__",
    f'<img class="brand-logo" src="{LOGO_DATA_URI}" alt="Stream Society" />' if LOGO_DATA_URI else "",
)


def build_youtube_inject_js(start_seconds: int, initial_state: dict[str, Any]) -> str:
    """Build Trusted-Types-safe JS for responsive full YouTube, mini player, and settings UI."""
    return (
        _YOUTUBE_INJECT_TEMPLATE
        .replace("__START_SECONDS__", str(int(start_seconds)))
        .replace("__INITIAL_STATE__", json.dumps(initial_state))
        .replace("__LOGO_DATA_URI__", json.dumps(LOGO_DATA_URI))
    )
