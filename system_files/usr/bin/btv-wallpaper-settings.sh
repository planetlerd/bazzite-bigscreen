#!/usr/bin/env bash
set -euo pipefail

GUIDE=$'bTV Wallpaper Picker\n\nControls: D-Pad / Arrows to move, A / Enter to select, B / Esc to go back.\nDesigned for the purple Bazzite theme with amber selection accents.'

kdialog --title "bTV Wallpaper" --geometry 720x320 --msgbox "$GUIDE" 2>/dev/null || true

mapfile -t candidates < <(
  {
    find /usr/share/wallpapers -maxdepth 3 -type f \( -iname '*bazzite*' -o -iname '*purple*' -o -iname '*violet*' -o -iname '*glass*' \) 2>/dev/null
    find /usr/share/wallpapers -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' \) 2>/dev/null \
      | grep -iE 'dark|night|nebula|galaxy|space|plasma|breeze' \
      | head -n 20
  } | awk '!seen[$0]++' | head -n 12
)

radio_args=()
first=1
for path in "${candidates[@]}"; do
  [ -f "$path" ] || continue
  label="$(basename "$(dirname "$path")") — $(basename "$path")"
  state="off"
  if [ "$first" -eq 1 ]; then
    state="on"
    first=0
  fi
  radio_args+=("$path" "$label" "$state")
done

radio_args+=("__reset__" "Reset to Bazzite Glass Default" "off")

selected=$(kdialog --title "bTV Wallpaper" --geometry 780x460 \
  --radiolist "Choose a wallpaper for Plasma Bigscreen:" "${radio_args[@]}" 2>/dev/null) || exit 0

[ -n "$selected" ] || exit 0

if [ "$selected" = "__reset__" ]; then
  target="/usr/share/wallpapers/bazzite-glass.png"
else
  target="$selected"
fi

if [ ! -f "$target" ]; then
  kdialog --title "bTV Wallpaper" --passivepopup "Wallpaper file not found: $target" 4 2>/dev/null || true
  exit 1
fi

plasma-apply-wallpaperimage "$target"
kdialog --title "bTV Wallpaper Updated" --passivepopup "Applied $(basename "$target")" 3 2>/dev/null || true
