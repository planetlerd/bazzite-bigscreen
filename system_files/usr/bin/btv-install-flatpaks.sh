#!/usr/bin/env bash
# First-boot system Flatpak installer for Bazzite Bigscreen.
# Triggered once by btv-install-flatpaks.service until /var/lib/btv-flatpaks-installed is created.
set -ouex pipefail

FLATPAK_REPO_URL="https://dl.flathub.org/repo/flathub.flatpakrepo"
MAX_ATTEMPTS=60

# Wait until the Flathub repo metadata is reachable (up to ~5 minutes)
attempt=0
until curl -fsSL --max-time 5 -o /dev/null "${FLATPAK_REPO_URL}"; do
  attempt=$((attempt + 1))
  if [ "${attempt}" -ge "${MAX_ATTEMPTS}" ]; then
    echo "ERROR: Timed out waiting for ${FLATPAK_REPO_URL}; skipping Flatpak install for now." >&2
    exit 0
  fi
  sleep 5
done

# Ensure the system-wide Flathub remote is configured
flatpak remote-add --system --if-not-exists flathub "${FLATPAK_REPO_URL}"

# Install preselected living-room media and streaming clients system-wide
flatpak install --system -y --noninteractive flathub \
  org.jellyfin.JellyfinDesktop \
  rocks.shy.VacuumTube \
  tv.plex.PlexHTPC \
  tv.kodi.Kodi