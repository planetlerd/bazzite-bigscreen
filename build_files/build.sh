#!/usr/bin/env bash
set -ouex pipefail

# Install KDE Plasma Bigscreen, HDMI-CEC support, input-monitoring dependencies, OSK, and UI tools
dnf5 install -y \
  plasma-bigscreen \
  libcec \
  python3-libcec \
  v4l-utils \
  python3-evdev \
  kdotool \
  maliit-keyboard \
  kdialog

# Ensure target binary directory exists
bin_dir="/usr/bin"
mkdir -p "${bin_dir}"

# Overlay custom configuration files and scripts onto the base OS image
if [ -d /ctx/system_files ]; then
  if [ -d /ctx/system_files/etc ]; then
    cp -rv /ctx/system_files/etc/. /etc/
  fi

  if [ -d /ctx/system_files/usr ]; then
    cp -rv /ctx/system_files/usr/. /usr/
  fi
fi

# Compile GSettings schemas so Maliit OSK overrides take effect
glib-compile-schemas /usr/share/glib-2.0/schemas

# Replace default Plasma Bigscreen splash logo with Bazzite logo
cp -f /usr/share/icons/hicolor/scalable/places/bazzite-logo.svg \
  /usr/share/plasma/look-and-feel/org.kde.plasma.bigscreen/contents/splash/images/logo-big.svg

# Fetch full-color SVG icons for preconfigured streaming webapps
icon_dir="/usr/share/icons/hicolor/scalable/apps"
mkdir -p "${icon_dir}"

# Map local icon name -> dashboard-icons slug : selfhst-icons fallback slug
declare -A WEBAPP_ICONS=(
  ["apple-tv"]="apple-tv-plus:apple-tv"
  ["disney-plus"]="disney-plus:disney-plus"
  ["hbo-max"]="max:max"
  ["hulu"]="hulu:hulu"
  ["netflix"]="netflix:netflix"
  ["paramount-plus"]="paramount-plus:paramount-plus"
  ["peacock"]="peacock:peacock"
  ["prime-video"]="prime-video:prime-video"
  ["twitch"]="twitch:twitch"
  ["youtube"]="youtube:youtube"
  ["youtube-tv"]="youtube-tv:youtube-tv"
)

cdn_host="cdn.jsdelivr.net"
dash_repo="gh/homarr-labs/dashboard-icons/svg"
selfhst_repo="gh/selfhst/icons/svg"

for icon_name in "${!WEBAPP_ICONS[@]}"; do
  IFS=":" read -r dash_slug selfhst_slug <<< "${WEBAPP_ICONS[$icon_name]}"
  target="${icon_dir}/${icon_name}.svg"

  dash_url="https://${cdn_host}/${dash_repo}/${dash_slug}.svg"
  selfhst_url="https://${cdn_host}/${selfhst_repo}/${selfhst_slug}.svg"

  # Try Homarr Dashboard Icons first, then fall back to selfh.st icons (no 403 trademark blocks)
  if ! curl -fsSL "${dash_url}" -o "${target}"; then
    curl -fsSL "${selfhst_url}" -o "${target}"
  fi
done

# Refresh icon theme cache so Plasma Bigscreen discovers all new webapp icons immediately
gtk-update-icon-cache -f /usr/share/icons/hicolor || true

# Make custom helper scripts and systemd sleep hooks executable
chmod +x \
  "${bin_dir}/bigscreen-force-close.py" \
  "${bin_dir}/bigscreen-webapp-pointer.py" \
  "${bin_dir}/bigscreen-steam-handoff.py" \
  "${bin_dir}/bigscreen-av-settings.sh" \
  "${bin_dir}/bigscreen-configure-autologin.sh" \
  "${bin_dir}/bigscreen-install-flatpaks.sh" \
  "${bin_dir}/bigscreen-cec-power.sh" \
  "${bin_dir}/bigscreen-launch-webapp.sh" \
  "/usr/lib/systemd/system-sleep/bigscreen-cec-sleep"

# Enable system and user services
systemctl enable bigscreen-configure-autologin.service
systemctl enable bigscreen-install-flatpaks.service
systemctl enable bigscreen-cec-boot.service
systemctl --global enable bigscreen-force-close.service
systemctl --global enable bigscreen-webapp-pointer.service
systemctl --global enable bigscreen-steam-handoff.service
