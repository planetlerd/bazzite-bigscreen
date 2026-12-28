# Bazzite Bigscreen

Bazzite reliability with KDE Plasma Bigscreen as the default Desktop Environment. Designed to replace streaming sticks by bringing a true "10 foot interface" to Home Theater PCs.

> **Repository:** [`https://github.com/planetlerd/bazzite-bigscreen`](https://github.com/planetlerd/bazzite-bigscreen)

---

## Preloaded Media & Streaming

The image comes ready to go with Flatpaks and webapps preconfigured for living-room playback:

### Preloaded Flatpaks

- **Jellyfin** — Self-hosted media client
- **Plex** — Media server & streaming client
- **VacuumTube** — Living-room YouTube client with built-in ad blocking and casting support
- **Kodi** — Open-source home theater media center

### Preconfigured Webapps

- Apple TV
- Disney+
- HBO Max
- Hulu
- Netflix
- Paramount+
- Peacock
- Prime Video
- Twitch

---

## Controls & Force-Kill Shortcuts

Close or force-kill frozen apps and streams from the couch without needing a keyboard or mouse. Core desktop and session processes are protected from being force-killed.

### Gamepad (Select + Start)

- **Tap / hold under 2.5s:** Closes the active window
- **Hold for 2.5s:** Force-kills the active app

### Media Remote (Back / Exit)

- **Tap / hold under 1.5s:** No close or kill action
- **Hold for 1.5s:** Closes the active window
- **Hold for 4.0s:** Force-kills the active app *(currently blocked in the script because the 1.5s close already marks the action as handled)*

---

## Setup & Installation

### Rebase / Image Deployment

The image does not create user accounts on its own (local prototype testing uses a `bazzite` account with password `bazzite`).

```bash
sudo bootc switch ghcr.io/planetlerd/bazzite-bigscreen:latest
systemctl reboot
