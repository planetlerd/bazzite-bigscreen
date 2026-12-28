# Bazzite Bigscreen

Bazzite reliability with KDE Plasma Bigscreen as the default Desktop Environment. Designed to replace streaming sticks by bringing a true "10 foot interface" to Home Theater PCs.

> **Repository:** [`https://github.com/planetlerd/bazzite-bigscreen`](https://github.com/planetlerd/bazzite-bigscreen)

---

## Highlights

* **KDE Plasma Bigscreen Default:** Boots directly into a living-room-friendly 10-foot interface designed for controllers and media remotes rather than desktop pointing devices.
* **Bazzite Foundation:** Built on an immutable Fedora-based gaming and HTPC base for reliable updates and rollbacks.
* **Dual Force-Kill Shortcuts:** Recover from frozen apps, streams, or games without getting off the couch using either a gamepad chord or a remote long-press.
* **Ready-to-Stream Media Stack:** Comes preloaded with self-hosted/media Flatpaks and streaming webapps out of the box.

---

## Preloaded Media & Streaming

### Preloaded Flatpaks

| App | Role | Notes |
| :--- | :--- | :--- |
| **Jellyfin** | Self-hosted media client | Stream personal libraries from a Jellyfin server |
| **Plex** | Media client & server support | Access Plex libraries and media services |
| **VacuumTube** | Living-room YouTube client | TV-style interface with ad blocking and casting support |
| **Kodi** | Home theater media center | Full HTPC media hub with add-on and library support |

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

## Controls & Force-Kill Shortcuts

Both a controller combination and a media remote long-press **force-kill** the active foreground application so a hung stream or game never locks up your living-room session:

| Input | Action | Behavior & Notes |
| :--- | :--- | :--- |
| **Select + Start (Hold)** | Force-kill active foreground app | Gamepad combo for immediately closing frozen apps or games |
| **Remote Back (Hold 2.5s)** | Force-kill active foreground app | Holding for **2.5 seconds** prevents accidental short-press exits |

---

## Setup & Installation

### Rebase / Image Deployment

Replace the registry path or tag below if your published container/OSTree image uses a different name or tag:

```bash
sudo bootc switch ghcr.io/planetlerd/bazzite-bigscreen:latest
systemctl reboot
