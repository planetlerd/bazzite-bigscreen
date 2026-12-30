# Bazzite Bigscreen

Most Linux HTPC setups either drop you onto a traditional mouse-and-keyboard desktop or boot straight into a gaming-only interface like Steam Big Picture, leaving streaming apps as an afterthought. At the same time, commercial streaming sticks lock you into ad-heavy interfaces, restrict sideloading, and collect viewing telemetry.

**Bazzite Bigscreen** bridges that gap by combining the atomic, self-updating reliability of **Bazzite (`bazzite:stable`)** with **KDE Plasma Bigscreen** giving you a true, ad-free "10-foot interface" built for the couch.

### How It Works Under the Hood

* **Curated Appliance Homescreen:** Ships with a custom wallpaper, cohesive dark theme, and every preloaded Flatpak and streaming webapp already pinned to the top Favorites row giving you a finished, ready-to-navigate dashboard on first boot.
* **Hands-Free Atomic Updates:** Powered by Universal Blue and `bootc`, OS images, drivers, and preinstalled Flatpaks update silently in the background and apply cleanly on reboot with zero maintenance and full rollback protection if anything ever goes wrong.
* **Zero-Click Couch Boot:** Auto-login is preconfigured out of the box, booting your HTPC straight into the KDE Plasma Bigscreen launcher without needing a keyboard at the login screen.
* **System-Level Force-Kill Daemon:** A custom background `systemd` service monitors gamepad (`Select + Start`) and media remote (`Back / Exit`) hold durations at the input level allowing you to cleanly close or force-kill hung apps even if the desktop shell stops responding.
* **Firefox Kiosk Webapps:** Preconfigured streaming services are launched via custom `.desktop` entries backed by Bazzite's default Firefox browser, supporting Widevine DRM playback out of the box (up to 1080p depending on provider DRM limits).
* **TV Remote & HDMI-CEC Ready:** Built-in HDMI-CEC support lets you control the interface with your existing TV remote on compatible HDMI 2.1 hardware or with a USB CEC adapter (such as the Pulse-Eight USB-CEC Adapter).

### Living-Room Tips & Expectations

* **First-Time Setup:** To enter Wi-Fi credentials and streaming passwords on day one, connect a temporary USB keyboard, use a mini wireless keyboard/air-mouse remote, or pair your phone via **KDE Connect** (preinstalled).
* **Navigating Streaming Webapps:** Because the preconfigured streaming services run as web wrappers around each provider's website, navigating inside those apps currently relies on virtual mouse/pointer input rather than native D-pad focus.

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

Dismiss or terminate unresponsive software right from your seat with zero extra peripherals. Core desktop components remain shielded from accidental termination.

### Gamepad (`Select + Start`) & Media Remote (`Back / Exit`)

* **Released under 1.5s** — **No action**: Ignores brief presses to avoid unintended exits.
* **Held for 1.5s** — **Close active window**: Requests a graceful exit for the focused app.
* **Held for 3.0s** — **Force-kill active app**: Immediately terminates frozen software or games.

---

## Hardware Requirements

Based on [upstream Bazzite system requirements](https://docs.bazzite.gg/Gaming/Hardware_compatibility_for_gaming/):

- **Architecture & Firmware:** 64-bit (`x86_64`) with UEFI enabled (CSM/Legacy BIOS is unsupported)
- **Processor:** 2GHz quad-core CPU or better
- **Memory:** 8GB RAM minimum
- **Graphics:** AMD or Intel GPU with Vulkan 1.3+ support (for NVIDIA GPUs, use [`bazzite-bigscreen-nvidia`](https://github.com/planetlerd/bazzite-bigscreen-nvidia))
- **Storage:** 64GB free space on an internal SSD (GPT partitioned)

---

## Setup & Installation

> **Repository:** [`https://github.com/planetlerd/bazzite-bigscreen`](https://github.com/planetlerd/bazzite-bigscreen)
>
> **Image Variant Notice:** This repository and image cover the standard **`bazzite-bigscreen`** build (non-NVIDIA). For NVIDIA GPUs, look for [`bazzite-bigscreen-nvidia`](https://github.com/planetlerd/bazzite-bigscreen-nvidia) instead.

---

### Rebase / Image Deployment

> Open a terminal and enter the following commands to rebase from your existing operating system to Bazzite Bigscreen:

```bash
sudo bootc switch ghcr.io/planetlerd/bazzite-bigscreen:latest
```
```bash
systemctl reboot
```

> If you run into issues or want to return to your previous OS image, run:

```bash
sudo bootc rollback
```
```bash
systemctl reboot
```

### Switching to Standard Desktop

If you need a traditional desktop environment for system configuration or maintenance:
1. Log out of your current Plasma Bigscreen session.
2. On the login screen, change the Desktop Environment (Session) selector from Plasma Bigscreen to Plasma.
3. Log back into your user account.

---

## Credits & License

* **Built on [Bazzite](https://bazzite.gg)** & **[Universal Blue](https://universal-blue.org)** — Atomic Linux gaming and desktop base image.
* **Powered by [KDE Plasma Bigscreen](https://plasma-bigscreen.org)** — Open-source 10-foot living-room interface for KDE Plasma.

Licensed under the [Apache License 2.0](LICENSE) — free to use, modify, and share with credit.
