#!/usr/bin/env bash
set -ouex pipefail

flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --system -y --noninteractive flathub \
  org.jellyfin.JellyfinDesktop \
  rocks.shy.VacuumTube \
  tv.plex.PlexHTPC \
  tv.kodi.Kodi
