# Bazzite Bigscreen

Bazzite reliability with KDE Plasma Bigscreen as the default Desktop Environment. Designed to replace streaming sticks by bringing a true "10 foot interface" to Home Theater PCs.

> **Repository:** [`https://github.com/planetlerd/bazzite-bigscreen`](https://github.com/planetlerd/bazzite-bigscreen)

---

## Preloaded Media & Streaming

The image comes ready to go with Flatpaks and webapps preconfigured for living-room playback:

### Preloaded Flatpaks

* **Jellyfin** — Self-hosted media client
* **Plex** — Media server & streaming client
* **VacuumTube** — Living-room YouTube client with built-in ad blocking and casting support
* **Kodi** — Open-source home theater media center

### Preconfigured Webapps

* Apple TV
* Disney+
* HBO Max
* Hulu
* Netflix
* Paramount+
* Peacock
* Prime Video
* Twitch

---

## Window Close & Force-Kill Shortcuts

An `evdev` input daemon (`asyncio` + `inotify` hot-plugging on `/dev/input/event*`) monitors gamepads and media remotes (`KEY_BACK`, `KEY_EXIT`) and uses `kdotool` plus `/proc/<pid>/comm` checks to close or force-kill (`SIGKILL`) the active foreground window without needing a keyboard or mouse.

### Gamepad (`BTN_SELECT` + `BTN_START`)

| Hold Duration | Action | Behavior |
| :--- | :--- | :--- |
| **Released before 2.5s** | Graceful close | Cancels the kill timer and runs `kdotool windowclose` on the active window |
| **Held for 2.5s** (`GAMEPAD_KILL_SEC`) | Force-kill (`SIGKILL`) | Terminates the active window's PID unless protected (`steamwebhelper` falls back to `windowclose`) |

### Media Remote (`KEY_BACK` / `KEY_EXIT`)

| Hold Duration | Action | Behavior |
| :--- | :--- | :--- |
| **Released before 1.5s** | No action | Timers cancel on key release |
| **Held for 1.5s** (`REMOTE_CLOSE_SEC`) | Graceful close | Runs `kdotool windowclose` on the active window |
| **Held for 4.0s** (`REMOTE_KILL_SEC`) | Force-kill (`SIGKILL`) | Intended escalation to `kill_active_window()` (note: currently gated by `if not action_taken:` after the `1.5s` close sets `action_taken = True`) |

### Safety & Device Filtering

* **Protected processes:** Never sends `SIGKILL` to `plasmashell`, `kwin_wayland`, `systemd`, `sddm`, `Xwayland`, or `steam`; `steamwebhelper` triggers a clean `windowclose` instead.
* **Virtual device filter:** Skips input devices whose name contains `"plasma"` or `"virtual"` to avoid duplicate events from `plasma-bigscreen-inputhandler`.

---

## Setup & Installation

### Rebase / Image Deployment

```bash
sudo bootc switch ghcr.io/planetlerd/bazzite-bigscreen:latest
systemctl reboot
