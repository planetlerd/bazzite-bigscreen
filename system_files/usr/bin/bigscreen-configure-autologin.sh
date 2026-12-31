#!/usr/bin/env bash
# Dynamically configure display manager autologin into KDE Plasma Bigscreen
# for the primary human user (UID >= 1000). Supports both Plasma Login Manager and SDDM.
set -euo pipefail

# Find the first real human user account (UID >= 1000, excluding nobody/65534)
PRIMARY_USER=$(awk -F: '$3 >= 1000 && $3 < 60000 && $1 != "nobody" { print $1; exit }' /etc/passwd)

# Exit cleanly if no user has been created yet (e.g., before first-boot account setup finishes)
if [ -z "${PRIMARY_USER}" ]; then
  exit 0
fi

write_autologin_conf() {
  local conf_dir="$1"
  local conf_file="${conf_dir}/99-bigscreen-autologin.conf"

  # Do not overwrite if a user or admin has already configured custom autologin
  if [ -f "${conf_file}" ]; then
    return 0
  fi

  mkdir -p "${conf_dir}"
  cat > "${conf_file}" << EOF
[Autologin]
Session=plasma-bigscreen-wayland.desktop
User=${PRIMARY_USER}
Relogin=false
EOF
}

# Configure Plasma Login Manager (Fedora 44+ / current Bazzite)
if systemctl list-unit-files plasmalogin.service >/dev/null 2>&1; then
  write_autologin_conf "/etc/plasmalogin.conf.d"
fi

# Configure SDDM (fallback for SDDM-based Bazzite builds)
if systemctl list-unit-files sddm.service >/dev/null 2>&1; then
  write_autologin_conf "/etc/sddm.conf.d"
fi
