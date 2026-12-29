# Bazzite Bigscreen (Testing)

Bazzite reliability with KDE Plasma Bigscreen as the default Desktop Environment. Designed to replace streaming sticks by bringing a true "10 foot interface" to Home Theater PCs.

> **Repository:** [[`https://github.com/planetlerd/bazzite-bigscreen:testing`](https://github.com/planetlerd/bazzite-bigscreen/tree/testing)]
>
> **Image Variant Notice:** This repository and image cover the standard **`bazzite-bigscreen:testing`** build (non-NVIDIA). For NVIDIA GPUs, look for [`bazzite-bigscreen-nvidia:testing`](https://github.com/planetlerd/bazzite-bigscreen-nvidia/tree/testing) instead.

---

## Hardware Requirements

- **CPU:** x86_64 processor
- **Memory:** 4GB RAM minimum
- **GPU:** AMD or Intel GPU (for NVIDIA GPUs, use [`bazzite-bigscreen-nvidia:testing`](https://github.com/planetlerd/bazzite-bigscreen-nvidia/tree/testing)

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

| Hold Duration | Action | Notes |
| :--- | :--- | :--- |
| **Released under 2.5s** | Close active window | Closes the current window cleanly |
| **Held for 2.5s** | Force-kill active app | Immediately force-kills hung apps or games |

### Media Remote (Back / Exit)

| Hold Duration | Action | Notes |
| :--- | :--- | :--- |
| **Released under 1.5s** | No action | Prevents accidental closes or kills on short presses |
| **Held for 1.5s** | Close active window | Closes the current window |
| **Held for 4.0s** | Force-kill active app | Intended to force-kill frozen apps *(currently blocked in the script because the 1.5s close already marks the action as handled)* |

---

## Setup & Installation

### Rebase / Image Deployment

This command targets **`bazzite-bigscreen:testing`** (see [`bazzite-bigscreen-nvidia:testing`](https://github.com/planetlerd/bazzite-bigscreen-nvidia/tree/testing) if you are deploying the NVIDIA variant). The image does not create user accounts on its own (local prototype testing uses a `bazzite` account with password `bazzite`).

```bash
sudo bootc switch ghcr.io/planetlerd/bazzite-bigscreen:testing
systemctl reboot
```
If you run into issues or want to return to your previous OS image, run:

```bash
sudo bootc rollback
systemctl reboot
```


### Switching to Standard Desktop

If you need a traditional desktop environment for system configuration or maintenance:
1. Log out of your current Plasma Bigscreen session.
2. On the login screen, change the Desktop Environment (Session) selector from Plasma Bigscreen to Plasma.
3. Log back into your user account.
