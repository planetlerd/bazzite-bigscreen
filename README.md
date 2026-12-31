# Bazzite Bigscreen

**Turn any HTPC into a zero-maintenance, ad-free streaming and gaming console.**

Most Linux HTPC setups drop you onto a traditional mouse-and-keyboard desktop or boot straight into a gaming-only UI like Steam Big Picture, leaving streaming apps as an afterthought. Meanwhile, commercial streaming sticks lock you into ad-heavy interfaces, restrict sideloading, and track your viewing habits.

**Bazzite Bigscreen** bridges that gap by combining the atomic, self-updating reliability of [**Bazzite (`bazzite:stable`)**](https://bazzite.gg) with [**KDE Plasma Bigscreen**](https://plasma-bigscreen.org), giving you a true, ad-free 10-foot interface built for the couch.

> **GPU Notice:** This repository builds the standard **`bazzite-bigscreen`** image for **AMD and Intel GPUs**. If your HTPC uses an NVIDIA GPU, use [**`bazzite-bigscreen-nvidia`**](https://github.com/planetlerd/bazzite-bigscreen-nvidia) instead.

[Key Features](#key-features) • [Preloaded Apps](#preloaded-apps--streaming) • [Controls](#controls--force-close-shortcuts) • [Requirements](#hardware-requirements) • [Installation](#installation--usage)

---

## Key Features

### Couch-First Experience
* **Ready-to-Use Homescreen:** Boots with a custom Bazzite splash, cohesive dark wallpaper (`convergence.jxl`), and every preloaded media app pinned to the top Favorites row.
* **Zero-Click Boot:** Automatically detects your primary user (`UID >= 1000`) and logs straight into KDE Plasma Bigscreen (`plasma-bigscreen-wayland`)—no keyboard or hardcoded usernames required.
* **TV Remote & HDMI-CEC Ready:** Powers on your TV and switches to the active input on boot/wake, puts the TV in standby on sleep, and supports wake-from-suspend via USB, Bluetooth, and CEC.
* **Smart Audio Routing:** Custom WirePlumber rules automatically prioritize HDMI/DisplayPort audio over analog jacks and handle hotplugging safely without blasting headphones at 100% volume.

### Seamless Gaming & App Control
* **Automatic Steam Controller Handoff:** Suspends Plasma Bigscreen's gamepad bindings and Guide/Home overlay while Steam Big Picture or a game is focused, giving Steam Input exclusive control and restoring couch navigation when you exit.
* **Input-Level Force-Close Daemon:** Monitors gamepad (`Select + Start`) and media remote (`Back / Exit`) holds directly via Linux `evdev` so you can close or force-close frozen apps even if the desktop shell stops responding.

### Zero-Maintenance Reliability
* **Hands-Free Atomic Updates:** Powered by [Universal Blue](https://universal-blue.org) and `bootc`, OS images, drivers, and Flatpaks update silently in the background and apply on reboot with full rollback protection.
* **Borderless Streaming Webapps:** Streaming services run in an isolated `firefox --kiosk` profile with Widevine DRM enabled out of the box (up to 1080p, depending on provider limits) and zero visible browser UI.

---

## Preloaded Apps & Streaming

Everything below is either preconfigured out of the box or automatically installed in the background once you connect to the internet on first boot:

### Native Living-Room Apps *(Full D-Pad & Remote Support)*
* **YouTube** *(via VacuumTube — ad-free living-room UI with casting)*
* **Jellyfin** *(Self-hosted media client)*
* **Plex** *(Media server & streaming client)*
* **Kodi** *(Open-source home theater media center)*

### Preconfigured Webapps *(Firefox Kiosk Mode)*
* **Video:** Netflix, Prime Video, Disney+, Hulu, HBO Max, Paramount+, Peacock, Apple TV
* **Live & Gaming:** YouTube TV, Twitch

---

## Controls & Force-Close Shortcuts

Close or exit unresponsive apps right from the couch without touching a keyboard. Core session components (`plasmashell`, `kwin_wayland`, `plasmalogin`, `steam`, etc.) are protected from accidental closure.

### Gamepad (`Select + Start`) & Media Remote (`Back / Exit`)

| Hold Duration | Action | Behavior |
| :--- | :--- | :--- |
| **Under 1.5s** | **No action** | Ignores brief presses to prevent accidental exits. |
| **1.5s** | **Close active window** | Requests a graceful window close (`kdotool windowclose`). |
| **3.0s** | **Force-close active app** | Immediately ends (`SIGKILL`) frozen software or games. |

---

## Hardware Requirements

Based on [upstream Bazzite system requirements](https://docs.bazzite.gg/Gaming/Hardware_compatibility_for_gaming/):

| Component | Requirement |
| :--- | :--- |
| **Architecture & Firmware** | 64-bit (`x86_64`) with **UEFI** enabled *(CSM/Legacy BIOS is unsupported)* |
| **Processor** | 2GHz quad-core CPU or better |
| **Memory** | 8GB RAM minimum |
| **Graphics** | AMD or Intel GPU with Vulkan 1.3+ *(for NVIDIA, use [`bazzite-bigscreen-nvidia`](https://github.com/planetlerd/bazzite-bigscreen-nvidia))* |
| **Storage** | 64GB free space on an internal **GPT-partitioned** SSD |

---

## Installation & Usage

### 1. Rebase from Bazzite or Fedora Atomic

Open a terminal on an existing Bazzite or Fedora Atomic installation and switch to the image:

```bash
sudo bootc switch ghcr.io/planetlerd/bazzite-bigscreen:latest
systemctl reboot
```

*(To roll back to your previous OS deployment at any time, run `sudo bootc rollback && systemctl reboot`.)*

### 2. First-Time Living-Room Setup

* **Initial Login & Wi-Fi:** On first boot, connect a temporary USB keyboard, a mini wireless air-mouse remote, or pair your phone via **KDE Connect** (preinstalled) to enter Wi-Fi credentials and sign into your streaming accounts. Once online, `bigscreen-install-flatpaks.service` automatically installs VacuumTube, Jellyfin, Plex, and Kodi.
* **Navigating Webapps:** Native apps (VacuumTube, Jellyfin, Plex, Kodi, Steam) support full D-pad/remote navigation. Because streaming webapps wrap each provider's website, navigating inside them requires a pointer (use a gamepad's right analog stick or an air-mouse remote).
* **Wake-from-Sleep:** To wake your HTPC using a Bluetooth controller, wireless dongle, or HDMI-CEC adapter, enable **Wake on USB / Resume by USB Device** in your motherboard's UEFI/BIOS settings.

### 3. Switching to Standard Desktop Mode

If you need a traditional desktop environment for system configuration or maintenance:

1. Press the **Guide / Home** button (or move your pointer to the top-left corner) to open the Plasma Bigscreen sidebar, then select **Log Out**.
2. On the login screen, change the **Desktop Session** selector from **Plasma Bigscreen (Wayland)** to **Plasma (Wayland)**.
3. Log back into your user account.

---

## Credits & License

* **Built on [Bazzite](https://bazzite.gg) & [Universal Blue](https://universal-blue.org)** — Atomic Linux gaming and desktop base image.
* **Powered by [KDE Plasma Bigscreen](https://plasma-bigscreen.org)** — Open-source 10-foot living-room interface for KDE Plasma.

Licensed under the [Apache License 2.0](LICENSE) — free to use, modify, and share with credit.
