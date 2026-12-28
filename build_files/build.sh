#!/usr/bin/env bash
set -ouex pipefail

dnf5 install -y \
  plasma-bigscreen \
  libcec \
  python3-libcec \
  v4l-utils \
  python3-evdev \
  kdotool

bin_dir="/usr/bin"
mkdir -p "${bin_dir}"

if [ -d /ctx/system_files ]; then
  if [ -d /ctx/system_files/etc ]; then
    cp -rv /ctx/system_files/etc/. /etc/
  fi

  if [ -d /ctx/system_files/usr ]; then
    cp -rv /ctx/system_files/usr/. /usr/
  fi
fi

chmod +x "${bin_dir}/bigscreen-input-exit.py" "${bin_dir}/bigscreen-install-flatpaks.sh"
systemctl enable bigscreen-flatpaks.service
systemctl --global enable bigscreen-input-exit.service
