#!/usr/bin/env python3
"""Unified 10-foot bTV Settings app (Themes, Wallpaper, AV)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

THEMES_MANIFEST = Path("/usr/share/btv/themes.json")
ACTIVE_CSS = Path.home() / ".config" / "btv" / "theme.css"
ACTIVE_JSON = Path.home() / ".config" / "btv" / "theme.json"
CONVERGENCE_DEFAULT = "/usr/share/wallpapers/convergence.png"
if not Path(CONVERGENCE_DEFAULT).exists():
    CONVERGENCE_DEFAULT = "/usr/share/wallpapers/convergence.jxl"


def load_active_theme() -> dict:
    if ACTIVE_JSON.exists():
        try:
            return json.loads(ACTIVE_JSON.read_text())
        except Exception:
            pass
    data = json.loads(THEMES_MANIFEST.read_text())
    return next(p for p in data["presets"] if p["id"] == data["default"])


def collect_wallpapers() -> list[str]:
    exts = {".png", ".jpg", ".jpeg", ".webp", ".jxl"}
    found = []
    if Path(CONVERGENCE_DEFAULT).exists():
        found.append(CONVERGENCE_DEFAULT)
    root = Path("/usr/share/wallpapers")
    if root.exists():
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix.lower() in exts:
                s = str(p)
                if s not in found:
                    found.append(s)
            if len(found) >= 36:
                break
    return found


def list_audio_sinks() -> list[tuple[str, str]]:
    try:
        out = subprocess.check_output(["pactl", "list", "short", "sinks"], text=True, timeout=1.5)
    except Exception:
        return []
    sinks = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            sinks.append((parts[1], parts[1]))
    return sinks


def initial_tab() -> str:
    for arg in sys.argv[1:]:
        if arg.startswith("--tab="):
            return arg.split("=", 1)[1].strip().lower()
    return "themes"


class BtvSettingsApp(Gtk.Application):
    def __init__(self, start_tab: str = "themes"):
        super().__init__(application_id="org.bazzite.btv.settings")
        self.current_tab = start_tab if start_tab in ("themes", "wallpaper", "av") else "themes"
        self.css_provider = None
        self.win = None
        self.content_area = None
        self.tab_buttons = {}
        self.nav_buttons = []
        self.nav_cols = 3
        self.scroller = None

    def apply_css(self):
        if not ACTIVE_CSS.exists():
            subprocess.run(["btv-theme-apply"], check=False)
        display = Gdk.Display.get_default()
        if not display or not ACTIVE_CSS.exists():
            return
        if self.css_provider is None:
            self.css_provider = Gtk.CssProvider()
            Gtk.StyleContext.add_provider_for_display(
                display, self.css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        self.css_provider.load_from_data(ACTIVE_CSS.read_bytes())

    def do_activate(self):
        self.apply_css()
        self.win = Gtk.ApplicationWindow(application=self, title="bTV Settings")
        self.win.add_css_class("btv-win")
        self.win.fullscreen()

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        outer.set_margin_top(36)
        outer.set_margin_bottom(36)
        outer.set_margin_start(48)
        outer.set_margin_end(48)
        self.win.set_child(outer)

        # Header + Tab bar
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=24)
        title = Gtk.Label(label="bTV Settings")
        title.add_css_class("btv-title")
        title.set_xalign(0.0)
        top.append(title)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        top.append(spacer)

        for tab_id, tab_label in (("themes", "Themes"), ("wallpaper", "Wallpaper"), ("av", "AV Settings")):
            tb = Gtk.Button(label=tab_label)
            tb.add_css_class("btv-tab")
            tb.set_focusable(True)
            tb.set_size_request(190, 62)
            tb.connect("clicked", lambda _b, t=tab_id: self.switch_tab(t, focus_zone="tabs"))
            top.append(tb)
            self.tab_buttons[tab_id] = tb
        outer.append(top)

        hint = Gtk.Label(label="D-Pad / Arrows to move  •  A / Enter to apply  •  B / Esc to close  •  L1/R1 switch tabs")
        hint.add_css_class("btv-subtitle")
        hint.set_xalign(0.0)
        outer.append(hint)

        self.scroller = Gtk.ScrolledWindow()
        self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroller.set_vexpand(True)
        self.scroller.set_hexpand(True)
        outer.append(self.scroller)

        self.content_area = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        self.content_area.set_hexpand(True)
        self.scroller.set_child(self.content_area)

        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key_ctrl.connect("key-pressed", self.on_key)
        self.win.add_controller(key_ctrl)

        self.switch_tab(self.current_tab)
        self.win.present()

    def clear_content(self):
        while (child := self.content_area.get_first_child()) is not None:
            self.content_area.remove(child)
        self.nav_buttons = []

    def switch_tab(self, tab_id: str, focus_zone: str = "grid"):
        self.current_tab = tab_id
        self.focus_zone = focus_zone
        tab_order = ["themes", "wallpaper", "av"]
        for tid, tb in self.tab_buttons.items():
            if tid == tab_id:
                tb.add_css_class("active")
            else:
                tb.remove_css_class("active")
        self.clear_content()
        if tab_id == "themes":
            self.build_themes_view()
        elif tab_id == "wallpaper":
            self.build_wallpaper_view()
        else:
            self.build_av_view()
        if focus_zone == "tabs":
            target = self.tab_buttons.get(tab_id)
            if target is not None:
                GLib.idle_add(lambda: (target.grab_focus(), False)[1])
        elif self.nav_buttons:
            GLib.idle_add(lambda: (self.nav_buttons[0].grab_focus(), False)[1])

    def build_themes_view(self):
        self.nav_cols = 3
        data = json.loads(THEMES_MANIFEST.read_text())
        active_id = load_active_theme()["id"]
        grid = Gtk.Grid(column_homogeneous=True, row_homogeneous=False, column_spacing=20, row_spacing=20)
        self.content_area.append(grid)

        for idx, preset in enumerate(data["presets"]):
            btn = Gtk.Button()
            btn.add_css_class("btv-tile")
            btn.set_focusable(True)
            btn.set_can_target(True)

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            # Live mini-swatch using inline style
            swatch = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            swatch.set_size_request(-1, 56)
            sw_prov = Gtk.CssProvider()
            sw_prov.load_from_data(
                f"box {{ background-color: {preset['canvas']}; border: 3px solid {preset['accent']}; border-radius: 10px; }}".encode()
            )
            swatch.get_style_context().add_provider(sw_prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            box.append(swatch)

            tag = "  ✓" if preset["id"] == active_id else ""
            lbl = Gtk.Label(label=f"{preset['name']}{tag}")
            lbl.add_css_class("btv-caption")
            lbl.set_xalign(0.0)
            box.append(lbl)

            sub = Gtk.Label(label=preset["subtitle"])
            sub.add_css_class("btv-subtitle")
            sub.set_xalign(0.0)
            box.append(sub)

            btn.set_child(box)
            btn.connect("clicked", lambda _b, pid=preset["id"]: self.on_pick_theme(pid))
            grid.attach(btn, idx % 3, idx // 3, 1, 1)
            self.nav_buttons.append(btn)

    def on_pick_theme(self, preset_id: str):
        subprocess.run(["btv-theme-apply", preset_id], check=False)
        self.apply_css()
        self.switch_tab("themes")

    def build_wallpaper_view(self):
        self.nav_cols = 3
        grid = Gtk.Grid(column_homogeneous=True, row_homogeneous=False, column_spacing=20, row_spacing=20)
        self.content_area.append(grid)

        for idx, path in enumerate(collect_wallpapers()):
            btn = Gtk.Button()
            btn.add_css_class("btv-tile")
            btn.set_focusable(True)
            btn.set_can_target(True)

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            frame = Gtk.Frame()
            frame.set_size_request(-1, 160)
            try:
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 480, 270, False)
                pic = Gtk.Picture.new_for_paintable(Gdk.Texture.new_for_pixbuf(pb))
                pic.set_content_fit(Gtk.ContentFit.COVER)
                pic.set_can_shrink(True)
                pic.set_hexpand(True)
                pic.set_vexpand(True)
                frame.set_child(pic)
            except Exception:
                pass
            box.append(frame)

            caption = "Convergence (Default)" if path == CONVERGENCE_DEFAULT else os.path.basename(path)
            lbl = Gtk.Label(label=caption)
            lbl.add_css_class("btv-caption")
            lbl.set_xalign(0.0)
            lbl.set_ellipsize(3)
            box.append(lbl)
            btn.set_child(box)

            btn.connect("clicked", lambda _b, p=path: self.on_pick_wallpaper(p))
            grid.attach(btn, idx % 3, idx // 3, 1, 1)
            self.nav_buttons.append(btn)

    def on_pick_wallpaper(self, path: str):
        subprocess.run(["plasma-apply-wallpaperimage", path], check=False)

    def build_av_view(self):
        self.nav_cols = 1
        sinks = list_audio_sinks()
        if not sinks:
            lbl = Gtk.Label(label="No audio outputs detected via pactl.")
            lbl.add_css_class("btv-caption")
            lbl.set_xalign(0.0)
            self.content_area.append(lbl)
            return

        hdr = Gtk.Label(label="Audio Output Sink")
        hdr.add_css_class("btv-caption")
        hdr.set_xalign(0.0)
        self.content_area.append(hdr)

        for sink_id, sink_name in sinks:
            btn = Gtk.Button()
            btn.add_css_class("btv-tile")
            btn.set_focusable(True)
            btn.set_can_target(True)
            lbl = Gtk.Label(label=sink_name)
            lbl.add_css_class("btv-caption")
            lbl.set_xalign(0.0)
            btn.set_child(lbl)
            btn.connect("clicked", lambda _b, s=sink_id: subprocess.run(["pactl", "set-default-sink", s], check=False))
            self.content_area.append(btn)
            self.nav_buttons.append(btn)

    def move_focus(self, delta: int):
        if not self.nav_buttons:
            return
        focused = self.win.get_focus()
        cur = 0
        for i, b in enumerate(self.nav_buttons):
            if b is focused:
                cur = i
                break
        nxt = max(0, min(len(self.nav_buttons) - 1, cur + delta))
        self.nav_buttons[nxt].grab_focus()
        adj = self.scroller.get_vadjustment()
        if adj is not None:
            row = nxt // self.nav_cols
            total_rows = max(1, (len(self.nav_buttons) + self.nav_cols - 1) // self.nav_cols)
            adj.set_value((row / total_rows) * max(0.0, adj.get_upper() - adj.get_page_size()))

    def on_key(self, _ctrl, keyval, _keycode, _state):
        tabs = ["themes", "wallpaper", "av"]
        if keyval in (Gdk.KEY_Escape, Gdk.KEY_BackSpace):
            self.quit()
            return True
        if keyval in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab, Gdk.KEY_Page_Down):
            self.switch_tab(tabs[(tabs.index(self.current_tab) + 1) % len(tabs)], focus_zone=self.focus_zone)
            return True
        if keyval == Gdk.KEY_Page_Up:
            self.switch_tab(tabs[(tabs.index(self.current_tab) - 1) % len(tabs)], focus_zone=self.focus_zone)
            return True
        if getattr(self, "focus_zone", "grid") == "tabs":
            cur_t = tabs.index(self.current_tab)
            if keyval in (Gdk.KEY_Left, Gdk.KEY_KP_Left):
                nxt_t = tabs[(cur_t - 1) % len(tabs)]
                self.switch_tab(nxt_t, focus_zone="tabs")
                return True
            if keyval in (Gdk.KEY_Right, Gdk.KEY_KP_Right):
                nxt_t = tabs[(cur_t + 1) % len(tabs)]
                self.switch_tab(nxt_t, focus_zone="tabs")
                return True
            if keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
                self.focus_zone = "grid"
                if self.nav_buttons:
                    self.nav_buttons[0].grab_focus()
                return True
            if keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
                return True
        if keyval in (Gdk.KEY_Left, Gdk.KEY_KP_Left):
            self.move_focus(-1)
            return True
        if keyval in (Gdk.KEY_Right, Gdk.KEY_KP_Right):
            self.move_focus(1)
            return True
        if keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            focused = self.win.get_focus()
            cur = next((i for i, b in enumerate(self.nav_buttons) if b is focused), 0)
            if cur < self.nav_cols:
                self.focus_zone = "tabs"
                tb = self.tab_buttons.get(self.current_tab)
                if tb is not None:
                    tb.grab_focus()
                return True
            self.move_focus(-self.nav_cols)
            return True
        if keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            self.move_focus(self.nav_cols)
            return True
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            focused = self.win.get_focus()
            if isinstance(focused, Gtk.Button):
                focused.emit("clicked")
                return True
        return False


if __name__ == "__main__":
    raise SystemExit(BtvSettingsApp(initial_tab()).run([]))
