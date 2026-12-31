#!/usr/bin/env bash
# First-boot system Flatpak installer for Bazzite Bigscreen.
# Triggered once by bigscreen-install-flatpaks.service until /var/lib/bigscreen-flatpaks-installed is created.
set -ouex pipefail

# Wait until Flathub is reachable (handles first-boot setups before Wi-Fi credentials are entered)
until curl -fsSL --head --max-time 5 https://dl.flathub.org/repo/ >/dev/null 2>&1; do
  sleep 5
done

# Ensure the system-wide Flathub remote is configured
flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo

# Install preselected living-room media and streaming clients system-wide
flatpak install --system -y --noninteractive flathub \
  org.jellyfin.JellyfinDesktop \
  rocks.shy.VacuumTube \
  tv.plex.PlexHTPC \
  tv.kodi.Kodi
