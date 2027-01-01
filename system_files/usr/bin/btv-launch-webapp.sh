#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <url> [app-class]" >&2
  exit 1
fi

URL="$1"
APP_CLASS="${2:-bigscreen-webapp}"
PROFILE_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/bazzite-bigscreen/firefox-kiosk"

mkdir -p "${PROFILE_DIR}/chrome"

# Seed Firefox kiosk preferences (Widevine DRM, VA-API hardware decode, custom CSS, OSK)
cat > "${PROFILE_DIR}/user.js" <<'EOF'
user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
user_pref("media.eme.enabled", true);
user_pref("media.hardware-video-decoding.force-enabled", true);
user_pref("media.ffmpeg.vaapi.enabled", true);
user_pref("browser.fullscreen.autohide", true);
user_pref("ui.osk.enabled", true);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.sessionstore.resume_from_crash", false);
EOF

# Hide any stray browser toolbars or fullscreen warnings in kiosk mode
cat > "${PROFILE_DIR}/chrome/userChrome.css" <<'EOF'
#navigator-toolbox,
#fullscr-toggler,
#fullscreen-warning {
  display: none !important;
  visibility: collapse !important;
}
EOF

# Hide desktop scrollbars while keeping wheel/stick scrolling active
cat > "${PROFILE_DIR}/chrome/userContent.css" <<'EOF'
* {
  scrollbar-width: none !important;
}
EOF

# Ensure native Wayland is active so <video> playback properly inhibits idle dimming
export MOZ_ENABLE_WAYLAND=1

if command -v firefox >/dev/null 2>&1; then
  exec firefox \
    --no-remote \
    --profile "${PROFILE_DIR}" \
    --class "${APP_CLASS}" \
    --kiosk "${URL}"
fi

exec flatpak run --filesystem="${PROFILE_DIR}:rw" org.mozilla.firefox \
  --no-remote \
  --profile "${PROFILE_DIR}" \
  --class "${APP_CLASS}" \
  --kiosk "${URL}"
