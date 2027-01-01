#!/usr/bin/env bash
set -euo pipefail

command -v kwriteconfig6 >/dev/null 2>&1 || exit 0

BAZZITE_PURPLE="139,92,246"
BAZZITE_PURPLE_ALT="109,40,217"
FOCUS_WHITE="250,250,250"

kwriteconfig6 --file kdeglobals --group General --key ColorScheme "BreezeDark"
kwriteconfig6 --file kdeglobals --group General --key AccentColor "$BAZZITE_PURPLE"
kwriteconfig6 --file kdeglobals --group General --key LastUsedCustomAccentColor "$BAZZITE_PURPLE"

kwriteconfig6 --file kdeglobals --group "Colors:Selection" --key BackgroundNormal "$BAZZITE_PURPLE"
kwriteconfig6 --file kdeglobals --group "Colors:Selection" --key BackgroundAlternate "$BAZZITE_PURPLE_ALT"
kwriteconfig6 --file kdeglobals --group "Colors:Selection" --key DecorationFocus "$FOCUS_WHITE"
kwriteconfig6 --file kdeglobals --group "Colors:Selection" --key DecorationHover "$FOCUS_WHITE"

for grp in \
  "Colors:Window" \
  "Colors:View" \
  "Colors:Button" \
  "Colors:Tooltip" \
  "Colors:Complementary" \
  "Colors:Header"; do
  kwriteconfig6 --file kdeglobals --group "$grp" --key DecorationFocus "$FOCUS_WHITE"
  kwriteconfig6 --file kdeglobals --group "$grp" --key DecorationHover "$FOCUS_WHITE"
done

python3 - <<'PY'
from pathlib import Path

cfg = Path.home() / ".config/kdeglobals"
if not cfg.exists():
    raise SystemExit(0)

lines = cfg.read_text().splitlines(keepends=True)
target_header = "[Colors:Header][Inactive]"
in_section = False
found_section = False
saw_focus = False
saw_hover = False
out = []

def flush_section():
    global saw_focus, saw_hover
    if in_section:
        if not saw_focus:
            out.append("DecorationFocus=250,250,250\n")
        if not saw_hover:
            out.append("DecorationHover=250,250,250\n")

for line in lines:
    stripped = line.strip()
    if stripped.startswith("[") and stripped.endswith("]"):
        flush_section()
        in_section = (stripped == target_header)
        if in_section:
            found_section = True
            saw_focus = False
            saw_hover = False
        out.append(line)
        continue

    if in_section:
        if stripped.startswith("DecorationFocus="):
            out.append("DecorationFocus=250,250,250\n")
            saw_focus = True
            continue
        if stripped.startswith("DecorationHover="):
            out.append("DecorationHover=250,250,250\n")
            saw_hover = True
            continue
    out.append(line)

flush_section()
if not found_section:
    if out and not out[-1].endswith("\n"):
        out.append("\n")
    out.append(f"{target_header}\nDecorationFocus=250,250,250\nDecorationHover=250,250,250\n")

cfg.write_text("".join(out))
PY
