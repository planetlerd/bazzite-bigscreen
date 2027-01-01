#!/usr/bin/env bash
set -euo pipefail

CONVERGENCE_DEFAULT="/usr/share/wallpapers/convergence.png"
[ -f "$CONVERGENCE_DEFAULT" ] || CONVERGENCE_DEFAULT="/usr/share/wallpapers/convergence.jxl"

collect_wallpapers() {
  {
    printf '%s\n' "$CONVERGENCE_DEFAULT"
    find /usr/share/wallpapers -type f \
      \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' -o -iname '*.jxl' \) 2>/dev/null
  } | awk 'NF && !seen[$0]++' | head -n 36
}

apply_wallpaper_preserve_blur() {
  local target="$1"
  [ -f "$target" ] || return 1

  if command -v plasma-apply-wallpaperimage >/dev/null 2>&1; then
    plasma-apply-wallpaperimage "$target" >/dev/null 2>&1 || true
  fi

  python3 - "$target" <<'PY'
import sys
from pathlib import Path

target = sys.argv[1]
cfg = Path.home() / ".config/plasma-org.kde.plasma.desktop-appletsrc"
if not cfg.exists():
    raise SystemExit(0)

lines = cfg.read_text().splitlines(keepends=True)
in_image_group = False
out = []
for line in lines:
    s = line.strip()
    if s.startswith("[") and s.endswith("]"):
        in_image_group = ("Wallpaper][org.kde.image" in s)
        out.append(line)
        continue
    if in_image_group and s.startswith("Image="):
        out.append(f"Image=file://{target}\n")
        continue
    out.append(line)
cfg.write_text("".join(out))
PY
}

mapfile -t WALLPAPERS < <(collect_wallpapers)
[ "${#WALLPAPERS[@]}" -gt 0 ] || exit 0

selected=""
choice_file="$(mktemp /tmp/btv-wallpaper-choice.XXXXXX)"
trap 'rm -f "$choice_file"' EXIT

if WALLPAPER_LIST="$(printf '%s\n' "${WALLPAPERS[@]}")" CONVERGENCE_DEFAULT="$CONVERGENCE_DEFAULT" \
  python3 - <<'PY' > "$choice_file" 2>/dev/null
import os, gi

gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

items = [p for p in os.environ["WALLPAPER_LIST"].splitlines() if p.strip()]
default_path = os.environ["CONVERGENCE_DEFAULT"]
chosen = []

css = b"""
window.btv-win { background-color: #140b24; }
label.btv-title { color: #fafafa; font-size: 26px; font-weight: 700; }
button.btv-tile {
    background: #22133d;
    border: 3px solid #4c2a85;
    border-radius: 16px;
    padding: 14px;
    color: #fafafa;
}
button.btv-tile:focus, button.btv-tile:hover {
    border: 5px solid #fafafa;
    background: #2f1954;
}
label.btv-caption { color: #fafafa; font-size: 18px; font-weight: 600; }
"""

def on_activate(app):
    display = Gdk.Display.get_default()
    if display:
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_display(
            display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    win = Gtk.ApplicationWindow(application=app, title="Wallpaper Settings")
    win.add_css_class("btv-win")
    win.fullscreen()

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
    outer.set_margin_top(36)
    outer.set_margin_bottom(36)
    outer.set_margin_start(48)
    outer.set_margin_end(48)
    win.set_child(outer)

    header = Gtk.Label(label="Wallpaper Settings  •  D-Pad / Arrows  •  A / Enter to apply  •  B / Esc to cancel")
    header.set_xalign(0.0)
    header.add_css_class("btv-title")
    outer.append(header)

    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroller.set_vexpand(True)
    scroller.set_hexpand(True)
    outer.append(scroller)

    grid = Gtk.Grid(column_homogeneous=True, row_homogeneous=False, column_spacing=24, row_spacing=24)
    grid.set_hexpand(True)
    scroller.set_child(grid)

    cols = 3
    buttons = []

    for idx, path in enumerate(items):
        btn = Gtk.Button()
        btn.add_css_class("btv-tile")
        btn.set_focusable(True)
        btn.set_can_target(True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 420, 220, True)
            tex = Gdk.Texture.new_for_pixbuf(pb)
            pic = Gtk.Picture.new_for_paintable(tex)
            pic.set_content_fit(Gtk.ContentFit.CONTAIN)
            pic.set_vexpand(True)
            box.append(pic)
        except Exception:
            pass

        caption = "Convergence (Default)" if path == default_path else os.path.basename(path)
        lbl = Gtk.Label(label=caption)
        lbl.add_css_class("btv-caption")
        box.append(lbl)
        btn.set_child(box)

        def on_clicked(_b, p=path):
            chosen.append(p)
            app.quit()

        btn.connect("clicked", on_clicked)
        grid.attach(btn, idx % cols, idx // cols, 1, 1)
        buttons.append((idx, path, btn))

    def move_focus(delta):
        focused = win.get_focus()
        cur = 0
        for i, _p, b in buttons:
            if b is focused:
                cur = i
                break
        nxt = max(0, min(len(buttons) - 1, cur + delta))
        target_btn = buttons[nxt][2]
        target_btn.grab_focus()
        adj = scroller.get_vadjustment()
        if adj is not None:
            row = nxt // cols
            total_rows = max(1, (len(buttons) + cols - 1) // cols)
            row_y = (row / total_rows) * max(0.0, adj.get_upper() - adj.get_page_size())
            adj.set_value(row_y)

    key_ctrl = Gtk.EventControllerKey()
    key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    def on_key(_ctrl, keyval, _keycode, _state):
        if keyval in (Gdk.KEY_Escape, Gdk.KEY_BackSpace):
            app.quit()
            return True
        if keyval in (Gdk.KEY_Left, Gdk.KEY_KP_Left):
            move_focus(-1)
            return True
        if keyval in (Gdk.KEY_Right, Gdk.KEY_KP_Right):
            move_focus(1)
            return True
        if keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            move_focus(-cols)
            return True
        if keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            move_focus(cols)
            return True
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            focused = win.get_focus()
            if isinstance(focused, Gtk.Button):
                focused.emit("clicked")
                return True
        return False
    key_ctrl.connect("key-pressed", on_key)
    win.add_controller(key_ctrl)

    win.present()
    if buttons:
        GLib.idle_add(buttons[0][2].grab_focus)

app = Gtk.Application(application_id="org.bazzite.btv.wallpaper")
app.connect("activate", on_activate)
app.run([])

if chosen:
    print(chosen[0])
PY
then
  selected=$(cat "$choice_file")
fi

if [ -z "$selected" ]; then
  args=("$CONVERGENCE_DEFAULT" "Convergence (Default)" "on")
  for p in "${WALLPAPERS[@]}"; do
    [ "$p" = "$CONVERGENCE_DEFAULT" ] && continue
    args+=("$p" "$(basename "$p")" "off")
  done
  selected=$(kdialog --title "Wallpaper Settings" --geometry 960x600 --radiolist "Wallpaper" "${args[@]}" 2>/dev/null) || exit 0
fi

[ -n "$selected" ] || exit 0
apply_wallpaper_preserve_blur "$selected"
kdialog --passivepopup "Applied $(basename "$selected")" 2 2>/dev/null || true
