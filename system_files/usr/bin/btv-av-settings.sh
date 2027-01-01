#!/usr/bin/env bash
set -euo pipefail

choice=$(kdialog --title "TV Audio & Display" --geometry 640x360 \
  --menu "Use D-Pad / Arrows to choose, A / Enter to open, B / Esc to exit.\n\nSelect a living-room setting:" \
  "audio" "Switch Audio Output (TV / AVR / Headphones)" \
  "scale" "Adjust TV UI Scaling (100% / 125% / 150% / 175%)" \
  "hdr"   "Toggle HDR on Primary Display" \
  "kcm"   "Open Full Plasma Display & Audio Settings" 2>/dev/null) || exit 0

case "$choice" in
  audio)
    # Build menu of PipeWire sinks via wpctl
    mapfile -t sinks < <(wpctl status | awk '/Sinks:/,/Sources:/' | grep -E '^\s*│?\s*\*?\s*[0-9]+\.' | sed -E 's/^[│[:space:]*]+//')
    menu_args=()
    for line in "${sinks[@]}"; do
      id="${line%%.*}"
      name="${line#*. }"
      name="${name%% \[vol:*}"
      menu_args+=("$id" "$name")
    done
    selected_sink=$(kdialog --title "Audio Output" --menu "Choose active audio device:" "${menu_args[@]}" 2>/dev/null) || exit 0
    wpctl set-default "$selected_sink"
    notify-send -a "Bazzite Bigscreen" "Audio Output Switched" "Active sink ID: $selected_sink"
    ;;
  scale)
    scale=$(kdialog --title "TV UI Scaling" --menu "Choose display scale factor:" \
      "1.0"  "100% (1080p TV)" \
      "1.25" "125% (1440p / Large 1080p)" \
      "1.5"  "150% (4K TV Recommended)" \
      "1.75" "175% (4K TV Large Text)" 2>/dev/null) || exit 0
    output=$(kscreen-doctor -o | awk '/Output:/ {print $3; exit}')
    kscreen-doctor "output.${output}.scale.${scale}"
    ;;
  hdr)
    output=$(kscreen-doctor -o | awk '/Output:/ {print $3; exit}')
    if kscreen-doctor -o | grep -q "HDR: enabled"; then
      kscreen-doctor "output.${output}.hdr.disable"
      notify-send -a "Bazzite Bigscreen" "Display" "HDR Disabled"
    else
      kscreen-doctor "output.${output}.hdr.enable"
      notify-send -a "Bazzite Bigscreen" "Display" "HDR Enabled"
    fi
    ;;
  kcm)
    systemsettings kcm_kscreen
    ;;
esac
