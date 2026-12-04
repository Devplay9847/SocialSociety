# Stream Society (Windows Floating Media Player + Chrome Companion)

Stream Society is an open-source, lightweight, translucent picture-in-picture desktop media player for Windows (built with Python, Edge WebView2, Win32, and a Chrome MV3 companion extension). Keep YouTube accessible in an always-on-top, edge-resizable floating overlay window with customizable themes, opacity, corner-badge minimize, and zero-key hot-corner toggle.

---

## Quick Setup (1 Minute)

### 1. Start the Ghost Desktop App
Double-click **`StreamSociety.exe`** (or run **`Install-StealthTube.bat`** to create Start Menu & Desktop shortcuts for **Stream Society**, opening directly on **YouTube Home** with a system tray icon).

> Dev launchers **`Start-StealthTube.vbs`** / **`Start-StealthTube.bat`** also run from the Python virtual environment.

### 2. Load the Chrome Extension
1. Open Chrome and go to `chrome://extensions`
2. Turn ON **Developer mode** (top-right toggle)
3. Click **Load unpacked** (or click **Reload** after updates)
4. Select the folder: `C:\Users\Devendra\StealthTube\extension`

---

## Features & Controls

- **YouTube Home Startup**: Launches directly on `youtube.com` so Search, Home feed, Subscriptions, Related videos, Comments, and Settings are immediately usable.
- **Hover Opacity Control**: Hover the top bar to adjust opacity live via the inline slider or by scrolling your mouse wheel over the toolbar.
- **Smooth Auto-Dim (`Ctrl + Alt + D`)**: Smoothly fades down to your chosen **Idle Dimmed Opacity** (`10%–65%`) when the cursor leaves, and fades back up to **Hover Opacity** on hover.
- **Corner-Edge Minimize Badge (`Ctrl + Alt + -`)**: Minimizes the player into a tiny floating pill attached to any screen corner or edge (`bottom_right`, `bottom_left`, `top_right`, `top_left`, `right_edge`, `left_edge`). Drag the badge to snap to any corner/edge, or click it to restore your **last open size**.
- **Shutdown Button (`⏻`)**: Located directly on the top bar, Settings card, tray menu, and Chrome popup.

---

## Keyboard Shortcuts

### Global Windows Hotkeys (Work From Any App)
| Shortcut | Action |
|---|---|
| **`Alt + ` `** *(backtick)* | **Primary: Minimize to Corner Badge ↔ Maximize / Restore** (works from any app) |
| **`Ctrl + Alt + -`** | Alternate Minimize to Corner Badge ↔ Restore Last Open Size |
| **`Ctrl + Alt + R`** | **Restore Last Open Size** (from badge, hidden, or mini size) |
| **`Ctrl + Alt + H`** | **Boss / Panic Hide** — pauses, mutes, and hides player & badge |
| **`Ctrl + Alt + Y`** | **Toggle Mini Video ↔ Full YouTube Browse** |
| **`Ctrl + Alt + X`** | **Click-Through Mode** — mouse clicks pass through to apps underneath |
| **`Ctrl + Alt + D`** | **Auto-Dim** — smooth fade when cursor leaves |
| **`Ctrl + Alt + M`** | **Terminal Camouflage Mode** — hides video frames and streams live captions as logs |
| **`Ctrl + Alt + P`** | **Play / Pause** without leaving your current window |
| **`Ctrl + Alt + [`** / **`]`** | Decrease / Increase Hover Opacity |

### Inside the Ghost Player (Accessibility & Playback)
| Shortcut | Action |
|---|---|
| **`Alt + A`** | Open / close **Stream Society Settings (`⚙`)** |
| **`Space`** or **`K`** | Play / Pause |
| **`C`** | Toggle Closed Captions (`CC`) |
| **`M`** | Mute / Unmute |
| **`J`** / **`L`** or **`←`** / **`→`** | Seek `-10s/+10s` or `-5s/+5s` |
| **`↑`** / **`↓`** | Volume `+10% / -10%` |
| **`F`** | Toggle Mini Video ↔ Full YouTube Browse |
| **`Esc`** | Close Settings panel |

### Chrome Shortcuts
| Shortcut | Action |
|---|---|
| **`Alt + G`** | Send current Chrome YouTube video to Ghost Desktop Player |
| **`Alt + B`** | Toggle Boss Hide / In-Chrome Work Notes Cloak |

---

## Building From Source

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\Build-Release.ps1
```

See [SIGNING_SETUP.md](SIGNING_SETUP.md) for local and CI release signing instructions.

---

## Code Signing Policy & Privacy

**Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).**

- **Code Signing Policy & Team Roles**: See [CODE_SIGNING.md](CODE_SIGNING.md) (`@Devplay9847` / Devendra Kumar serves as Committer, Reviewer, and Approver with MFA enabled).
- **Privacy Policy**: Stream Society runs locally on Windows and loads YouTube (`youtube.com`) inside your local WebView2 session with an optional local-only bridge on `127.0.0.1:48621` for the Chrome extension. This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.
- **License**: [MIT License](LICENSE) — Built by **Devendra Kumar**.
