#!/usr/bin/env bash
set -ouex pipefail

dnf5 install -y \
  plasma-bigscreen \
  libcec \
  python3-libcec \
  v4l-utils \
  python3-evdev \
  kdotool

if [ -d /ctx/system_files ]; then
  cp -rv --remove-destination /ctx/system_files/. /
fi

chmod +x /usr/local/bin/bigscreen-input-exit.py
systemctl enable bigscreen-input-exit.service
