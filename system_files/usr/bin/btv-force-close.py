#!/usr/bin/env python3
"""
System-level input monitor for Bazzite Bigscreen.
Listens directly to Linux evdev input nodes (/dev/input/event*) for:
  - Gamepad chord: Select + Start
  - TV / Media remote keys: Back or Exit

Behavior:
  - Hold 1.5s -> Gracefully close the currently focused window via kdotool
  - Hold 3.0s -> Force-close (SIGKILL) the focused application's process
  - Core desktop/session components are shielded from accidental termination
"""

import asyncio
import ctypes
import os
import signal
import struct
import evdev
from evdev import ecodes

# Button combination required on gamepads (both must be held simultaneously)
GAMEPAD_CHORD = {ecodes.BTN_SELECT, ecodes.BTN_START}

# Single-key triggers supported on TV remotes (HDMI-CEC, IR receivers, 2.4GHz air mice)
REMOTE_BACK_KEYS = {ecodes.KEY_BACK, ecodes.KEY_EXIT}

# Hold thresholds in seconds for graceful close vs. force-close
HOLD_CLOSE_SEC = 1.5
HOLD_FORCE_CLOSE_SEC = 3.0

# Core desktop and session processes that must never be force-closed
PROTECTED_PROCS = {
    "plasmashell",
    "plasma-bigscreen-inputhandler",
    "kwin_wayland",
    "ksmserver",
    "systemd",
    "sddm",
    "Xwayland",
    "steam",
}

# Fixed notification ID so consecutive status toasts overwrite the same popup
NOTIFY_REPLACE_ID = 9910

# Linux kernel inotify bitmask flags for watching /dev/input hotplug events
IN_CREATE = 0x00000100   # Triggered when a new /dev/input/event* node appears
IN_ATTRIB = 0x00000004   # Triggered when udev finishes setting ACL/permissions on the node
IN_NONBLOCK = 0o4000     # Non-blocking file descriptor flag for asyncio event loop integration


async def run_cmd(*args: str) -> str:
    """Run an external CLI command without blocking the asyncio loop and return stdout."""
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    stdout, _ = await proc.communicate()
    return stdout.decode("utf-8", errors="ignore").strip()


async def notify(summary: str, body: str = "", expire_ms: int = 2500):
    """Display an on-screen KDE desktop notification, replacing any prior toast from this daemon."""
    args = [
        "notify-send",
        "-a",
        "Bigscreen Force-Close",
        "-r",
        str(NOTIFY_REPLACE_ID),
        "-t",
        str(expire_ms),
        summary,
    ]
    if body:
        args.append(body)
    try:
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.communicate()
    except Exception:
        # Ignore notification failures (e.g., if notification daemon is temporarily busy)
        pass


async def get_active_window_info() -> tuple[str, int | None, str]:
    """Query KWin via kdotool for the focused window ID, its PID, and its /proc process name."""
    win_id = await run_cmd("kdotool", "getactivewindow")
    if not win_id:
        return "", None, ""

    pid_str = await run_cmd("kdotool", "getwindowpid", win_id)
    if not pid_str.isdigit():
        return win_id, None, ""

    pid = int(pid_str)
    # Guard against invalid or init PIDs
    if pid <= 1:
        return win_id, pid, ""

    # Read short executable name from Linux /proc filesystem
    proc_name = ""
    try:
        with open(f"/proc/{pid}/comm", "r") as f:
            proc_name = f.read().strip()
    except Exception:
        pass

    return win_id, pid, proc_name


async def close_active_window():
    """Request a graceful window close via KWin/kdotool."""
    win_id, _, proc_name = await get_active_window_info()
    if not win_id:
        return
    await run_cmd("kdotool", "windowclose", win_id)
    label = proc_name or f"window {win_id}"
    await notify("Closing Active Window", label, expire_ms=2000)


async def force_close_active_window():
    """Send SIGKILL to the focused application's PID unless it is protected."""
    win_id, pid, proc_name = await get_active_window_info()
    if not win_id or pid is None or pid <= 1:
        return

    try:
        # Close Steam overlay/browser child windows gracefully instead of closing Steam itself
        if proc_name == "steamwebhelper":
            await close_active_window()
            return

        # Never terminate core compositor, shell, or session processes
        if proc_name in PROTECTED_PROCS:
            await notify("Protected Process Skipped", f"{proc_name} (PID {pid})", expire_ms=2500)
            return

        os.kill(pid, signal.SIGKILL)
        label = f"{proc_name} (PID {pid})" if proc_name else f"PID {pid}"
        await notify("Force-Closed Active App", label, expire_ms=2500)
    except Exception:
        pass


async def poll_gamepad_path(path: str):
    """
    Monitor a gamepad's evdev node using short open-read-close cycles (every 50ms).

    Why we don't keep the device permanently open:
    KDE's plasma-bigscreen-inputhandler checks whether another process holds an open
    file descriptor on a gamepad and suppresses its own controller navigation if so.
    Briefly opening, draining queued EV_KEY events, and closing avoids blocking KDE.
    """
    pressed = set()
    close_task = None
    force_close_task = None
    closed = False
    force_closed = False

    async def delayed_close():
        """Timer task: triggers graceful window close after HOLD_CLOSE_SEC."""
        nonlocal closed
        await asyncio.sleep(HOLD_CLOSE_SEC)
        if not closed and not force_closed:
            closed = True
            await close_active_window()

    async def delayed_force_close():
        """Timer task: triggers SIGKILL after HOLD_FORCE_CLOSE_SEC."""
        nonlocal force_closed
        await asyncio.sleep(HOLD_FORCE_CLOSE_SEC)
        if not force_closed:
            force_closed = True
            await force_close_active_window()

    try:
        while True:
            # Attempt to open the gamepad node; retry if temporarily unavailable
            try:
                dev = evdev.InputDevice(path)
            except OSError:
                await asyncio.sleep(1.0)
                continue

            try:
                while True:
                    # Drain all pending input events without blocking
                    events = []
                    try:
                        for ev in dev.read():
                            events.append(ev)
                    except BlockingIOError:
                        pass

                    for event in events:
                        if event.type != ecodes.EV_KEY:
                            continue

                        # Key/button pressed down (value == 1)
                        if event.value == 1:
                            pressed.add(event.code)
                            # Start both countdown timers once Select + Start are held together
                            if GAMEPAD_CHORD.issubset(pressed) and close_task is None and force_close_task is None:
                                closed = False
                                force_closed = False
                                close_task = asyncio.create_task(delayed_close())
                                force_close_task = asyncio.create_task(delayed_force_close())
                                await notify(
                                    "Select + Start Held",
                                    f"Hold {HOLD_CLOSE_SEC:.1f}s to close window; hold {HOLD_FORCE_CLOSE_SEC:.1f}s to force-close",
                                    expire_ms=3100,
                                )

                        # Key/button released (value == 0)
                        elif event.value == 0:
                            pressed.discard(event.code)
                            # Cancel any pending close/force-close timers if either chord button is released early
                            if not GAMEPAD_CHORD.issubset(pressed):
                                if close_task is not None:
                                    close_task.cancel()
                                    close_task = None
                                if force_close_task is not None:
                                    force_close_task.cancel()
                                    force_close_task = None

                    # Close file descriptor between 50ms polls; re-opening raises OSError if unplugged
                    dev.close()
                    dev = None
                    await asyncio.sleep(0.05)
                    dev = evdev.InputDevice(path)
            except OSError:
                # Controller was disconnected; exit task so active_paths cleanup runs
                return
            finally:
                if dev is not None:
                    try:
                        dev.close()
                    except Exception:
                        pass
    finally:
        # Ensure dangling timer tasks are always cleaned up on exit
        if close_task:
            close_task.cancel()
        if force_close_task:
            force_close_task.cancel()


async def watch_remote(device: evdev.InputDevice):
    """
    Continuously stream events from a TV/media remote or keyboard device and
    trigger close/force-close timers when KEY_BACK or KEY_EXIT is held down.
    """
    close_task = None
    force_close_task = None
    active_key = None
    closed = False
    force_closed = False

    async def delayed_close():
        """Timer task: triggers graceful window close after HOLD_CLOSE_SEC."""
        nonlocal closed
        await asyncio.sleep(HOLD_CLOSE_SEC)
        if not closed and not force_closed:
            closed = True
            await close_active_window()

    async def delayed_force_close():
        """Timer task: triggers SIGKILL after HOLD_FORCE_CLOSE_SEC."""
        nonlocal force_closed

    async def delayed_force_close():
        """Timer task: triggers SIGKILL after HOLD_FORCE_CLOSE_SEC."""
        nonlocal force_closed
        await asyncio.sleep(HOLD_FORCE_CLOSE_SEC)
        if not force_closed:
            force_closed = True
            await force_close_active_window()

    try:
        async for event in device.async_read_loop():
            if event.type != ecodes.EV_KEY or event.code not in REMOTE_BACK_KEYS:
                continue

            # Initial key-down event (ignore value == 2 auto-repeat events)
            if event.value == 1 and active_key is None:
                active_key = event.code
                closed = False
                force_closed = False
                close_task = asyncio.create_task(delayed_close())
                force_close_task = asyncio.create_task(delayed_force_close())
                await notify(
                    "Back / Exit Held",
                    f"Hold {HOLD_CLOSE_SEC:.1f}s to close window; hold {HOLD_FORCE_CLOSE_SEC:.1f}s to force-close",
                    expire_ms=3100,
                )

            # Key released before or after timers complete
            elif event.value == 0 and event.code == active_key:
                if close_task:
                    close_task.cancel()
                if force_close_task:
                    force_close_task.cancel()
                close_task = None
                force_close_task = None
                active_key = None
    except OSError:
        # Remote dongle or CEC adapter was unplugged
        pass
    finally:
        if close_task:
            close_task.cancel()
        if force_close_task:
            force_close_task.cancel()
        device.close()


def try_attach_device(path: str, active_paths: set):
    """Inspect a /dev/input/event* device's capabilities and attach the appropriate watcher."""
    if path in active_paths or not path.startswith("/dev/input/event"):
        return
    try:
        dev = evdev.InputDevice(path)
        name_lower = (dev.name or "").lower()

        # Ignore virtual uinput devices spawned by Plasma Bigscreen to avoid duplicate triggers
        if "plasma" in name_lower or "virtual" in name_lower:
            dev.close()
            return

        caps = dev.capabilities().get(ecodes.EV_KEY, [])

        # Classify as gamepad if it exposes both Start and Select buttons
        if ecodes.BTN_START in caps and ecodes.BTN_SELECT in caps:
            dev.close()
            active_paths.add(path)
            task = asyncio.create_task(poll_gamepad_path(path))
            task.add_done_callback(lambda _: active_paths.discard(path))

        # Otherwise classify as remote/keyboard if it exposes Back or Exit keys
        elif any(k in caps for k in REMOTE_BACK_KEYS):
            active_paths.add(path)
            task = asyncio.create_task(watch_remote(dev))
            task.add_done_callback(lambda _: active_paths.discard(path))
        else:
            dev.close()
    except Exception:
        # Ignore devices we lack permission to open (e.g., power buttons, internal ACPI nodes)
        pass


async def main():
    """Attach all currently connected input devices and monitor /dev/input for hotplugging."""
    active_paths = set()

    # Scan existing /dev/input/event* nodes at startup
    for path in evdev.list_devices():
        try_attach_device(path, active_paths)

    # Set up a native Linux inotify watch on /dev/input via libc (zero extra dependencies)
    libc = ctypes.CDLL("libc.so.6", use_errno=True)
    fd = libc.inotify_init1(IN_NONBLOCK)
    libc.inotify_add_watch(fd, b"/dev/input", IN_CREATE | IN_ATTRIB)

    loop = asyncio.get_running_loop()

    def on_inotify_event():
        """Parse raw inotify structs whenever a device node is created or updated in /dev/input."""
        try:
            data = os.read(fd, 4096)
        except BlockingIOError:
            return

        idx = 0
        while idx < len(data):
            # Unpack C struct inotify_event header: (int wd, uint32 mask, uint32 cookie, uint32 len)
            _, _, _, name_len = struct.unpack_from("iIII", data, idx)
            idx += 16
            name = data[idx : idx + name_len].rstrip(b"\x00").decode("utf-8", errors="ignore")
            idx += name_len

            if name.startswith("event"):
                path = f"/dev/input/{name}"
                # Wait 250ms so udev finishes applying user ACL permissions before opening
                loop.call_later(0.25, try_attach_device, path, active_paths)

    # Register inotify file descriptor with asyncio and run forever until service stops
    loop.add_reader(fd, on_inotify_event)
    try:
        await asyncio.Event().wait()
    finally:
        loop.remove_reader(fd)
        os.close(fd)


if __name__ == "__main__":
    asyncio.run(main())
