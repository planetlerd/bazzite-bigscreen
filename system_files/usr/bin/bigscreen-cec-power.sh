#!/usr/bin/env bash
# Hardware-agnostic HDMI-CEC TV power & active-source controller
# Usage: bigscreen-cec-power.sh [on|standby]

ACTION="${1:-on}"

# 1. Native kernel HDMI-CEC devices (/dev/cec0, /dev/cec1, etc.) via v4l-utils (cec-ctl)
if command -v cec-ctl >/dev/null 2>&1; then
  for dev in /dev/cec*; do
    [ -c "$dev" ] || continue
    if [ "$ACTION" = "on" ]; then
      # Register as Playback device, wake TV (Image View On), and claim Active Source
      cec-ctl -d "$dev" --playback >/dev/null 2>&1 || true
      cec-ctl -d "$dev" --to 0 --image-view-on >/dev/null 2>&1 || true
      cec-ctl -d "$dev" --to 0 --active-source >/dev/null 2>&1 || true
    elif [ "$ACTION" = "standby" ]; then
      # Put TV into standby when HTPC suspends or powers off
      cec-ctl -d "$dev" --to 0 --standby >/dev/null 2>&1 || true
    fi
  done
fi

# 2. Pulse-Eight / external USB-CEC adapters via libcec (cec-client)
if command -v cec-client >/dev/null 2>&1; then
  # Check if any USB-CEC adapter is actually attached before spawning cec-client
  if cec-client -l 2>/dev/null | grep -q "device:"; then
    if [ "$ACTION" = "on" ]; then
      printf "on 0\nas\n" | cec-client -s -d 1 >/dev/null 2>&1 || true
    elif [ "$ACTION" = "standby" ]; then
      printf "standby 0\n" | cec-client -s -d 1 >/dev/null 2>&1 || true
    fi
  fi
fi
