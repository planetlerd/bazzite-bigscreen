# bTV

**Turn any HTPC into a zero-maintenance streaming and gaming console.**

Most Linux HTPC setups drop you onto a desktop or boot straight into a gaming-only UI like Steam Big Picture, treating streaming apps as an afterthought. Commercial streaming sticks lock you into ad-heavy interfaces, restrict sideloading, and track viewing habits.

**bTV** combines [**Bazzite (`bazzite:stable`)**](https://bazzite.gg) with [**KDE Plasma Bigscreen**](https://plasma-bigscreen.org) for an ad-free, controller- and remote-friendly 10-foot interface.

> **GPU Notice:** This image targets **AMD and Intel GPUs**. For NVIDIA GPUs, use [**`btv-nvidia`**](https://github.com/planetlerd/btv-nvidia).

---

## Key Features

- **Zero-Click Boot to Bigscreen:** Automatically logs your primary user (UID greater than or equal to 1000) into `plasma-bigscreen-wayland` with pre-pinned media apps, a custom splash screen, and `convergence.jxl` wallpaper.
- **TV Remote & HDMI-CEC:** Powers on your TV and selects the input on boot/wake, puts the TV in standby on sleep, and supports wake-from-suspend via USB, Bluetooth, and CEC.
- **Smart Audio & Quick AV Switcher:** WirePlumber rules prioritize HDMI/DisplayPort audio over analog jacks without blasting headphones at 100%, paired with a **TV Audio & Display** launcher for output, scaling, and HDR tweaks.
- **On-Screen Keyboard:** Preconfigured `maliit-keyboard` opens automatically on Wayland text fields.
- **Automatic Steam Controller Handoff:** Suspends Plasma Bigscreen's gamepad bindings and Guide/Home overlay while Steam Big Picture or a game is focused, then restores couch controls on exit.
- **Context-Aware Webapp Gamepad Mode:** Turns your controller into a media remote/pointer inside streaming webapps.
- **Input-Level Force-Close Daemon:** Monitors gamepad (`Select + Start`) and media remote (`Back / Exit`) holds via `evdev` to close or kill frozen apps.
- **Hands-Free Atomic Updates:** Built on [Universal Blue](https://universal-blue.org) and `bootc`, OS images, drivers, and Flatpaks update in the background with rollback support.
- **Borderless Kiosk Webapps:** Streaming sites run in an isolated native-Wayland `firefox --kiosk` profile with Widevine DRM, hardware decoding, hidden scrollbars, and playback screen-dimming inhibition.

---

## Preloaded Apps & Streaming

Once connected to the internet on first boot, `bigscreen-install-flatpaks.service` installs native apps alongside preconfigured kiosk webapps:

- **Native Living-Room Apps:** YouTube (via VacuumTube with casting), Jellyfin, Plex, Kodi
- **Streaming Webapps (Firefox Kiosk):** Netflix, Prime Video, Disney+, Hulu, HBO Max, Paramount+, Peacock, Apple TV, YouTube TV, Twitch

---

## Controls & Shortcuts

### Streaming Webapp Controller Mapping *(Kiosk Webapps Only)*

| Input | Action |
| :--- | :--- |
| **Right Stick** | Move cursor |
| **Left Stick / D-Pad Up & Down** | Scroll page |
| **D-Pad Left & Right** | Seek backward / forward |
| **`A` / Cross** | Left click |
| **`B` / Circle** | Browser Back (`Alt + Left`) |
| **`X` / Square** | Play / Pause (`Space`) |

### Force-Close Holds: Gamepad (`Select + Start`) & Media Remote (`Back / Exit`)

Core session processes (`plasmashell`, `kwin_wayland`, `plasmalogin`, `steam`, etc.) are protected from accidental closure.

| Hold Duration | Action | Behavior |
| :--- | :--- | :--- |
| **Under 1.5s** | None | Prevents accidental exits |
| **1.5s** | Close active window | Sends graceful close (`kdotool windowclose`) |
| **3.0s** | Force-close active app | Sends `SIGKILL` to frozen software or games |

---

## Hardware Requirements

Based on [upstream Bazzite requirements](https://docs.bazzite.gg/Gaming/Hardware_compatibility_for_gaming/):

- **Architecture & Firmware:** 64-bit (`x86_64`) with **UEFI** (Legacy BIOS/CSM unsupported)
- **CPU:** 2 GHz quad-core or better
- **RAM:** 8 GB minimum
- **GPU:** AMD or Intel with Vulkan 1.3+ (see [`btv-nvidia`](https://github.com/planetlerd/btv-nvidia) for NVIDIA)
- **Storage:** 64 GB free on an internal **GPT-partitioned** SSD

---

## Installation & Usage

### 1. Rebase from Bazzite or Fedora Atomic

```bash
sudo bootc switch ghcr.io/planetlerd/btv:latest
systemctl reboot
```

To roll back to the previous deployment:

```bash
sudo bootc rollback && systemctl reboot
```

### 2. First-Time Setup

- **Wake from Sleep:** Enable **Wake on USB / Resume by USB Device** in your UEFI/BIOS to wake the HTPC via Bluetooth controllers, wireless dongles, or HDMI-CEC adapters.

### 3. Switching to Desktop Mode

1. Open the Plasma Bigscreen sidebar (Guide/Home button or top-left pointer) and select **Log Out**.
2. On the login screen, switch the session from **Plasma Bigscreen (Wayland)** to **Plasma (Wayland)**.
3. Log back in.

---

## Credits & License

Built on [**Bazzite**](https://bazzite.gg) and [**Universal Blue**](https://universal-blue.org), powered by [**KDE Plasma Bigscreen**](https://plasma-bigscreen.org). Licensed under the [Apache License 2.0](LICENSE).