#!/usr/bin/env bash
set -ouex pipefail

# Install KDE Plasma Bigscreen, HDMI-CEC support, input-monitoring dependencies, OSK, UI tools, and ImageMagick
dnf5 install -y \
  plasma-bigscreen \
  libcec \
  python3-libcec \
  v4l-utils \
  python3-evdev \
  kdotool \
  maliit-keyboard \
  kdialog \
  ImageMagick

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

# Pre-blur convergence.jxl in place so both plasmalogin and Plasma Bigscreen use it
if [ -f /usr/share/wallpapers/convergence.jxl ]; then
  if magick /usr/share/wallpapers/convergence.jxl -blur 0x24 /usr/share/wallpapers/convergence-blurred.jxl 2>/dev/null; then
    mv -f /usr/share/wallpapers/convergence-blurred.jxl /usr/share/wallpapers/convergence.jxl
  else
    magick /usr/share/wallpapers/convergence.jxl -blur 0x24 /usr/share/wallpapers/convergence-blurred.png
    echo "WARNING: ImageMagick could not encode JXL; created /usr/share/wallpapers/convergence-blurred.png instead."
  fi
fi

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
  "${bin_dir}/btv-force-close.py" \
  "${bin_dir}/btv-theme-apply" \
  "${bin_dir}/btv-settings.py" \
  "${bin_dir}/btv-webapp-pointer.py" \
  "${bin_dir}/btv-steam-handoff.py" \
  "${bin_dir}/btv-configure-autologin.sh" \
  "${bin_dir}/btv-install-flatpaks.sh" \
  "${bin_dir}/btv-cec-power.sh" \
  "${bin_dir}/btv-launch-webapp.sh" \
  "/usr/lib/systemd/system-sleep/btv-cec-sleep"

# Enable system and user services
systemctl enable btv-configure-autologin.service
systemctl enable btv-install-flatpaks.service
systemctl enable btv-cec-boot.service
systemctl --global enable btv-force-close.service
systemctl --global enable btv-webapp-pointer.service
systemctl --global enable btv-steam-handoff.service