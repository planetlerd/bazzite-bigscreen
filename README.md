# bTV

**Turn any living-room PC into a simple, ad-free streaming and gaming console.**

**bTV** combines [**Bazzite**](https://bazzite.gg) with [**KDE Plasma Bigscreen**](https://plasma-bigscreen.org) to give you a clean TV interface built for controllers and remotes—without ads, clutter, or tracking.

> **GPU Notice:** Built for **AMD and Intel graphics**. If you have an NVIDIA graphics card, use [**`btv-nvidia`**](https://github.com/planetlerd/btv-nvidia) instead.

---

## Key Features

- **Straight to Your TV Interface:** Boots directly into the living-room menu with your favorite apps pinned and ready to go.
- **TV Remote & Power Sync:** Automatically turns your TV on and switches to the right input when you wake your PC, and puts the TV to sleep when you're done.
- **Easy Audio, Display & Wallpaper Settings:** Sends sound to your TV automatically, with simple launchers for TV audio/display tweaks and changing wallpapers.
- **Built-In On-Screen Keyboard:** Pops up automatically whenever you need to type a search or password.
- **Seamless Gaming Handoff:** Switches controls cleanly when you launch Steam or a game, then returns to TV navigation when you exit.
- **Controller-Friendly Streaming:** Use your gamepad like a remote to browse, click, scroll, and play/pause inside streaming apps.
- **Quick Exit for Frozen Apps:** Hold `Select + Start` on a controller (or `Back / Exit` on a remote) to close or force-quit stuck apps.
- **Automatic Background Updates:** System updates and apps stay up to date automatically, with an easy option to roll back if anything ever goes wrong.

---

## Included Apps

Once connected to the internet on first boot, bTV sets up your apps automatically:

- **Built-In Apps:** YouTube, Jellyfin, Plex, Kodi
- **Streaming Services:** Netflix, Prime Video, Disney+, Hulu, HBO Max, Paramount+, Peacock, Apple TV, YouTube TV, Twitch

---

## Controls

### Streaming Apps

| Button | Action |
| :--- | :--- |
| **Right Stick** | Move cursor |
| **Left Stick / D-Pad Up & Down** | Scroll page |
| **D-Pad Left & Right** | Skip backward / forward |
| **`RT` / `LT` (Triggers)** | Left / Right click |
| **`A` / Cross** | Select / Click |
| **`B` / Circle** | Go back |
| **`X` / Square** | Play / Pause (Backspace when keyboard is open) |
| **`L1` / `R1`** | Jump between fields (Move cursor left / right when keyboard is open) |

### Closing or Force-Quitting Apps (`Select + Start` or Remote `Back / Exit`)

Core TV and gaming menus are protected so you can't close them by accident.

| Hold Time | What Happens |
| :--- | :--- |
| **Under 1.5 seconds** | Nothing (prevents accidental exits) |
| **1.5 seconds** | Closes the current app |
| **3 seconds** | Force-quits a frozen app or game |

---

## Hardware Requirements

- **System:** 64-bit PC with modern UEFI firmware
- **Processor:** 2 GHz quad-core or better
- **Memory:** 8 GB RAM minimum
- **Graphics:** AMD or Intel ([`btv-nvidia`](https://github.com/planetlerd/btv-nvidia) for NVIDIA)
- **Storage:** 64 GB free on an SSD

---

## Install & Usage

### Install or Update

```bash
sudo bootc switch ghcr.io/planetlerd/btv:latest
systemctl reboot
```

### Roll Back to the Previous Version

```bash
sudo bootc rollback && systemctl reboot
```

### Wake Your PC with a Remote or Controller

Turn on **Wake on USB** in your PC's BIOS/UEFI settings so Bluetooth controllers, wireless dongles, and TV remotes can wake it from sleep.

### Switch to Desktop Mode

Log out of **Plasma Bigscreen**, choose **Plasma** on the login screen, and log back in.

---

## Credits & License

Built on [**Bazzite**](https://bazzite.gg) and [**Universal Blue**](https://universal-blue.org), powered by [**KDE Plasma Bigscreen**](https://plasma-bigscreen.org). [Apache License 2.0](LICENSE).
