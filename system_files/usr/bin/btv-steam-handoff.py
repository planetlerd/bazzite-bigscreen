#!/usr/bin/env python3
"""
Automatic input handoff daemon between KDE Plasma Bigscreen and Steam.

Behavior:
  - When Steam (Big Picture / desktop client) or a Steam game (steam_app_*, gamescope)
    is the active focused window:
      1. Sets `inputSuppressed = true` and `enabled = false` on
         org.kde.plasma.bigscreen.inputhandler.
      2. Disables the Guide/Home button (`setStartButtonEnabledWhenSuppressed(..., false)`)
         for every connected controller so pressing Home/Guide opens the Steam overlay
         instead of the KDE Plasma Bigscreen navigation sidebar.
  - When focus returns to Plasma Bigscreen or another app (or Steam exits):
      Explicitly restores `enabled = true`, `inputSuppressed = false`,
      `gameControllerEnabled = true`, and re-enables the Home/Guide button so
      couch navigation resumes immediately without getting stuck.
  - Does not touch /dev/input/event* file descriptors, so bigscreen-force-kill.service
    continues working normally while Steam is active.
"""

import asyncio
import re

DBUS_DEST = "org.kde.plasma.bigscreen.inputhandler"
DBUS_PATH = "/InputHandler"
DBUS_IFACE = "org.kde.plasma.bigscreen.inputhandler"

# Window classes and process names belonging to Steam or launched Steam games
STEAM_PROCS = {"steam", "steamwebhelper", "gamescope", "reaper"}
POLL_INTERVAL_IDLE_SEC = 1.5
POLL_INTERVAL_ACTIVE_SEC = 0.5


async def run_cmd(*args: str) -> str:
    """Execute a CLI command asynchronously and return stripped stdout."""
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    stdout, _ = await proc.communicate()
    return stdout.decode("utf-8", errors="ignore").strip()


async def set_dbus_bool(prop_name: str, value: bool):
    """Set a boolean property on org.kde.plasma.bigscreen.inputhandler via gdbus."""
    bool_str = "true" if value else "false"
    await run_cmd(
        "gdbus",
        "call",
        "--session",
        "--dest",
        DBUS_DEST,
        "--object-path",
        DBUS_PATH,
        "--method",
        "org.freedesktop.DBus.Properties.Set",
        DBUS_IFACE,
        prop_name,
        f"<boolean {bool_str}>",
    )


async def set_home_button_enabled(enabled: bool):
    """Enable or disable the Guide/Home button sidebar trigger on all connected controllers."""
    raw = await run_cmd(
        "gdbus",
        "call",
        "--session",
        "--dest",
        DBUS_DEST,
        "--object-path",
        DBUS_PATH,
        "--method",
        f"{DBUS_IFACE}.connectedControllers",
    )
    # Extract controller uniqueIdentifier strings from the GVariant array output
    identifiers = re.findall(r"'([^']+)'|\"([^\"]+)\"", raw)
    bool_str = "true" if enabled else "false"
    for match in identifiers:
        uid = match[0] or match[1]
        if uid:
            await run_cmd(
                "gdbus",
                "call",
                "--session",
                "--dest",
                DBUS_DEST,
                "--object-path",
                DBUS_PATH,
                "--method",
                f"{DBUS_IFACE}.setStartButtonEnabledWhenSuppressed",
                uid,
                bool_str,
            )


async def is_steam_focused() -> bool:
    """Return True if the active Wayland window belongs to Steam or a Steam game."""
    win_id = await run_cmd("kdotool", "getactivewindow")
    if not win_id:
        return False

    # Check window class first (catches Steam Big Picture and steam_app_<appid> games)
    win_class = (await run_cmd("kdotool", "getwindowclassname", win_id)).lower()
    if "steam" in win_class or win_class.startswith("gamescope"):
        return True

    # Fall back to checking /proc/<pid>/comm for the focused window's PID
    pid_str = await run_cmd("kdotool", "getwindowpid", win_id)
    if pid_str.isdigit():
        pid = int(pid_str)
        if pid > 1:
            try:
                with open(f"/proc/{pid}/comm", "r") as f:
                    proc_name = f.read().strip().lower()
                if proc_name in STEAM_PROCS or proc_name.startswith("steam_app_"):
                    return True
            except Exception:
                pass

    return False


async def apply_handoff_state(in_steam: bool):
    """Toggle Plasma Bigscreen input handler and Home/Guide button interception."""
    if in_steam:
        await set_home_button_enabled(False)
        await set_dbus_bool("inputSuppressed", True)
        await set_dbus_bool("enabled", False)
    else:
        # Explicitly restore all properties so Plasma Bigscreen never stays stuck after Steam exits
        await set_dbus_bool("enabled", True)
        await set_dbus_bool("inputSuppressed", False)
        await set_dbus_bool("gameControllerEnabled", True)
        await set_home_button_enabled(True)


async def main():
    last_state: bool | None = None
    try:
        while True:
            current_state = await is_steam_focused()
            if current_state != last_state:
                await apply_handoff_state(current_state)
                last_state = current_state
            await asyncio.sleep(
                POLL_INTERVAL_ACTIVE_SEC if current_state else POLL_INTERVAL_IDLE_SEC
            )
    finally:
        # Always restore Plasma Bigscreen input and Home button if the service stops or restarts
        await apply_handoff_state(False)


if __name__ == "__main__":
    asyncio.run(main())
