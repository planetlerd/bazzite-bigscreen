#!/usr/bin/env bash
set -ouex pipefail

dnf5 install -y \
  plasma-bigscreen \
  libcec \
  python3-libcec \
  v4l-utils \
  python3-evdev \
  kdotool

bin_dir="/usr/local/bin"

if [ -d /ctx/system_files ]; then
  if [ -d /ctx/system_files/etc ]; then
    cp -rv /ctx/system_files/etc/. /etc/
  fi

  if [ -d /ctx/system_files/usr/local/bin ]; then
    if [ -L /usr/local ]; then
      mkdir -p /var/usrlocal/bin
      cp -rv /ctx/system_files/usr/local/bin/. /var/usrlocal/bin/
      bin_dir="/var/usrlocal/bin"
    else
      mkdir -p /usr/local/bin
      cp -rv /ctx/system_files/usr/local/bin/. /usr/local/bin/
    fi
  fi

  if [ -d /ctx/system_files/usr/share/applications ]; then
    mkdir -p /usr/share/applications
    cp -rv /ctx/system_files/usr/share/applications/. /usr/share/applications/
  fi
fi

chmod +x "${bin_dir}/bigscreen-input-exit.py" "${bin_dir}/bigscreen-install-flatpaks.sh"
systemctl enable bigscreen-input-exit.service bigscreen-flatpaks.service
