#!/usr/bin/env bash
set -euo pipefail

GUIDE=$'Living Room A/V Settings\n\nControls: D-Pad / Arrows to move, A / Enter to select, B / Esc to go back.\nTip: Use Audio Output for AVR/TV switching, or UI Scaling for 4K readability.'

kdialog --title "bTV Audio & Display" --geometry 720x320 --msgbox "$GUIDE" 2>/dev/null || true

choice=$(kdialog --title "bTV Audio & Display" --geometry 720x420 \
  --radiolist "Choose a setting to configure:" \
  "audio" "Audio Output — Switch TV / AVR / Headphones" "on" \
  "scale" "UI Scaling — 100% / 125% / 150% / 175%" "off" \
  "hdr"   "HDR — Toggle HDR on Primary Display" "off" \
  "kcm"   "Advanced — Full Plasma Display & Audio Settings" "off" 2>/dev/null) || exit 0

case "$choice" in
  audio)
    mapfile -t sinks < <(wpctl status | awk '/Sinks:/,/Sources:/' | grep -E '^\s*│?\s*\*?\s*[0-9]+\.' | sed -E 's/^[│[:space:]*]+//')
    radio_args=()
    first=1
    for line in "${sinks[@]}"; do
      id="${line%%.*}"
      name="${line#*. }"
      name="${name%% \[vol:*}"
      state="off"
      if [ "$first" -eq 1 ]; then
        state="on"
        first=0
      fi
      radio_args+=("$id" "$name" "$state")
    done
    [ "${#radio_args[@]}" -gt 0 ] || exit 0
    selected_sink=$(kdialog --title "Audio Output" --geometry 720x420 \
      --radiolist "Select the active playback sink:" "${radio_args[@]}" 2>/dev/null) || exit 0
    wpctl set-default "$selected_sink"
    kdialog --title "Audio Output Updated" --passivepopup "Switched default audio sink to #$selected_sink" 3 2>/dev/null || true
    ;;
  scale)
    scale=$(kdialog --title "TV UI Scaling" --geometry 720x400 \
      --radiolist "Select display scaling for your TV:" \
      "1.0"  "100% — 1080p TV" "off" \
      "1.25" "125% — 1440p / Large 1080p" "off" \
      "1.5"  "150% — 4K TV (Recommended)" "on" \
      "1.75" "175% — 4K TV (Large Text)" "off" 2>/dev/null) || exit 0
    output=$(kscreen-doctor -o | awk '/Output:/ {print $3; exit}')
    kscreen-doctor "output.${output}.scale.${scale}"
    kdialog --title "Scaling Applied" --passivepopup "Set ${output} scale to ${scale}" 3 2>/dev/null || true
    ;;
  hdr)
    output=$(kscreen-doctor -o | awk '/Output:/ {print $3; exit}')
    if kscreen-doctor -o | grep -q "HDR: enabled"; then
      kscreen-doctor "output.${output}.hdr.disable"
      kdialog --title "HDR Updated" --passivepopup "HDR disabled on ${output}" 3 2>/dev/null || true
    else
      kscreen-doctor "output.${output}.hdr.enable"
      kdialog --title "HDR Updated" --passivepopup "HDR enabled on ${output}" 3 2>/dev/null || true
    fi
    ;;
  kcm)
    systemsettings kcm_kscreen
    ;;
esac
