#!/usr/bin/env bash
set -euo pipefail

command -v kwriteconfig6 >/dev/null 2>&1 || exit 0

kwriteconfig6 --file kdeglobals --group General --key AccentColor "245,158,11"
kwriteconfig6 --file kdeglobals --group General --key LastUsedCustomAccentColor "245,158,11"
kwriteconfig6 --file kdeglobals --group "Colors:Selection" --key BackgroundNormal "245,158,11"
kwriteconfig6 --file kdeglobals --group "Colors:Selection" --key BackgroundAlternate "217,119,6"
kwriteconfig6 --file kdeglobals --group "Colors:Selection" --key DecorationFocus "250,250,250"
kwriteconfig6 --file kdeglobals --group "Colors:Selection" --key DecorationHover "250,250,250"
