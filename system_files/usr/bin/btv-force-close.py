#!/usr/bin/env python3
"""
System-level input monitor for bTV.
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
import sys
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
# (Steam and games are intentionally allowed so frozen games/clients can be killed)
PROTECTED_PROCS = {
    "plasmashell",
    "plasma-bigscreen-inputhandler",
    "kwin_wayland",
    "ksmserver",
    "systemd",
    "sddm",
    "Xwayland",
}

# Fixed notification ID so consecutive status toasts overwrite the same popup
NOTIFY_REPLACE_ID = 9910

# Linux kernel inotify bitmask flags for watching /dev/input hotplug events
IN_CREATE = 0x00000100   # Triggered when a new /dev/input/event* node appears
IN_ATTRIB = 0x00000004   # Triggered when udev finishes setting ACL/permissions on the node
IN_NONBLOCK = 0o4000     # Non-blocking file descriptor flag for asyncio event loop integration


def is_primary_gamepad_device(dev) -> bool:
    name = (dev.name or "").lower()
    blocked_suffixes = (
        " mouse",
        " keyboard",
        " consumer control",
        " touchpad",
        " motion sensors",
        "imu",
        " accelerometer",
        " gyroscope",
        " headset",
    )
    if any(name.endswith(s) or f"{s} " in name for s in blocked_suffixes):
        return False

    caps = dev.capabilities()
    keys = set(caps.get(ecodes.EV_KEY, []))
    abs_codes = {c for c, _ in caps.get(ecodes.EV_ABS, [])}

    has_sticks = {ecodes.ABS_X, ecodes.ABS_Y}.issubset(abs_codes)
    has_face = ecodes.BTN_SOUTH in keys or ecodes.BTN_A in keys
    has_chord = ecodes.BTN_START in keys and ecodes.BTN_SELECT in keys
    return has_sticks and (has_chord or has_face)


def log_msg(msg: str):
    """Write diagnostic messages to stderr for journalctl."""
    print(f"[btv-force-close] {msg}", file=sys.stderr, flush=True)


async def run_cmd(*args: str) -> str:
    """Run an external CLI command without blocking the asyncio loop and return stdout."""
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        err_text = stderr.decode("utf-8", errors="ignore").strip()
        log_msg(f"Command failed ({' '.join(args)}): rc={proc.returncode} {err_text}")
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
    except Exception as exc:
        log_msg(f"notify-send error: {exc}")


async def get_active_window_info() -> tuple[str, int | None, str]:
    """Query KWin via kdotool for the focused window ID, its PID, and its /proc process name."""
    win_id = await run_cmd("kdotool", "getactivewindow")
    if not win_id:
        return "", None, ""

    pid_str = await run_cmd("kdotool", "getwindowpid", win_id)
    if not pid_str.isdigit():
        return win_id, None, ""

    pid = int(pid_str)
    if pid <= 1:
        return win_id, pid, ""

    proc_name = ""
    try:
        with open(f"/proc/{pid}/comm", "r") as f:
            proc_name = f.read().strip()
    except Exception as exc:
        log_msg(f"Failed reading /proc/{pid}/comm: {exc}")

    return win_id, pid, proc_name


async def get_active_webapp_unit() -> tuple[str, int | None]:
    """Return (unit_name, main_pid) for the newest active bTV webapp user unit, if any."""
    out = await run_cmd(
        "systemctl",
        "--user",
        "list-units",
        "--state=running",
        "--plain",
        "--no-legend",
        "app-btv*webapp*.service",
    )
    units = [line.split()[0] for line in out.splitlines() if line.strip()]
    if not units:
        return "", None
    unit = units[-1]
    pid_str = await run_cmd("systemctl", "--user", "show", "-p", "MainPID", "--value", unit)
    pid = int(pid_str) if pid_str.isdigit() and int(pid_str) > 1 else None
    return unit, pid


async def close_active_window():
    """Request a graceful window close via KWin/kdotool."""
    win_id, pid, proc_name = await get_active_window_info()
    if not win_id or proc_name in PROTECTED_PROCS:
        unit, pid = await get_active_webapp_unit()
        if unit:
            log_msg(f"Graceful close fallback stopping {unit} (MainPID={pid})")
            await run_cmd("systemctl", "--user", "stop", unit)
            await notify("Closing Webapp", unit, expire_ms=2000)
            return
        if not win_id:
            log_msg("Graceful close skipped: no active window ID")
            return
    log_msg(f"Graceful close requested: win={win_id} pid={pid} comm={proc_name}")
    await run_cmd("kdotool", "windowclose", win_id)
    label = proc_name or f"window {win_id}"
    await notify("Closing Active Window", label, expire_ms=2000)


async def force_close_active_window():
    """Send SIGKILL to the focused application's PID unless it is protected."""
    win_id, pid, proc_name = await get_active_window_info()
    if not win_id or pid is None or pid <= 1 or proc_name in PROTECTED_PROCS:
        unit, unit_pid = await get_active_webapp_unit()
        if unit:
            log_msg(f"Force-close fallback killing {unit} (MainPID={unit_pid})")
            await run_cmd("systemctl", "--user", "kill", "-s", "KILL", unit)
            await notify("Force-Closed Webapp", unit, expire_ms=2500)
            return
        if not win_id or pid is None or pid <= 1:
            log_msg(f"Force-close skipped: invalid win={win_id} pid={pid}")
            return

    try:
        if proc_name in PROTECTED_PROCS:
            log_msg(f"Force-close skipped protected process: {proc_name} (PID {pid})")
            await notify("Protected Process Skipped", f"{proc_name} (PID {pid})", expire_ms=2500)
            return

        log_msg(f"Sending SIGKILL to {proc_name or 'unknown'} (PID {pid}, win={win_id})")
        os.kill(pid, signal.SIGKILL)
        label = f"{proc_name} (PID {pid})" if proc_name else f"PID {pid}"
        await notify("Force-Closed Active App", label, expire_ms=2500)
    except Exception as exc:
        log_msg(f"Force-close error for PID {pid}: {exc}")



def find_matching_gamepad_path(expected_name: str, expected_phys: str | None) -> str | None:
    for path in sorted(evdev.list_devices()):
        try:
            dev = evdev.InputDevice(path)
        except OSError:
            continue
        try:
            same_phys = bool(expected_phys) and getattr(dev, "phys", None) == expected_phys
            same_name = dev.name == expected_name
            if same_phys or same_name:
                return path
        finally:
            dev.close()
    return None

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

    def cancel_timers():
        nonlocal close_task, force_close_task
        if close_task is not None:
            close_task.cancel()
            close_task = None
        if force_close_task is not None:
            force_close_task.cancel()
            force_close_task = None

    def reset_chord_state():
        nonlocal closed, force_closed
        pressed.clear()
        closed = False
        force_closed = False
        cancel_timers()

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

    expected_name = None
    expected_phys = None
    try:
        while True:
            try:
                dev = evdev.InputDevice(path)
                expected_name = getattr(dev, 'name', None)
                expected_phys = getattr(dev, 'phys', None)
            except OSError:
                # Clear stale chord state if the device node cannot be opened
                reset_chord_state()
                await asyncio.sleep(1.0)
                continue

            try:
                while True:
                    events = []
                    try:
                        for ev in dev.read():
                            events.append(ev)
                    except BlockingIOError:
                        pass

                    for event in events:
                        if event.type != ecodes.EV_KEY:
                            continue

                        if event.value == 1:
                            pressed.add(event.code)
                            if GAMEPAD_CHORD.issubset(pressed) and close_task is None and force_close_task is None:
                                closed = False
                                force_closed = False
                                close_task = asyncio.create_task(delayed_close())
                                force_close_task = asyncio.create_task(delayed_force_close())
                                log_msg(f"Select+Start held on {path}; timers started")
                                await notify(
                                    "Select + Start Held",
                                    f"Hold {HOLD_CLOSE_SEC:.1f}s to close window; hold {HOLD_FORCE_CLOSE_SEC:.1f}s to force-close",
                                    expire_ms=3100,
                                )

                        elif event.value == 0:
                            pressed.discard(event.code)
                            if not GAMEPAD_CHORD.issubset(pressed):
                                cancel_timers()

                    # Close file descriptor between 50ms polls; re-opening raises OSError if unplugged
                    dev.close()
                    dev = None
                    await asyncio.sleep(0.015)
                    try:
                        dev = evdev.InputDevice(path)
                    except OSError as exc:
                        matched = find_matching_gamepad_path(expected_name, expected_phys)
                        if matched and matched != path:
                            path = matched
                            try:
                                dev = evdev.InputDevice(path)
                            except OSError as retry_exc:
                                log_msg(f"Reopen error on {path}: {retry_exc}")
                                cancel_timers()
                                await asyncio.sleep(0.2)
                                break
                        else:
                            log_msg(f"Reopen error on {path}: {exc}")
                            cancel_timers()
                            await asyncio.sleep(0.2)
                            break
            except OSError:
                log_msg(f"Gamepad disconnected or lost read on {path}")
                reset_chord_state()
                return
            finally:
                if dev is not None:
                    try:
                        dev.close()
                    except Exception:
                        pass
    finally:
        reset_chord_state()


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

    def cancel_timers():
        nonlocal close_task, force_close_task
        if close_task is not None:
            close_task.cancel()
            close_task = None
        if force_close_task is not None:
            force_close_task.cancel()
            force_close_task = None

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
        async for event in device.async_read_loop():
            if event.type != ecodes.EV_KEY or event.code not in REMOTE_BACK_KEYS:
                continue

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

            elif event.value == 0 and event.code == active_key:
                cancel_timers()
                active_key = None
    except OSError:
        log_msg(f"Remote device disconnected: {device.path}")
    finally:
        cancel_timers()
        try:
            device.close()
        except Exception:
            pass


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

        if is_primary_gamepad_device(dev):
            dev.close()
            active_paths.add(path)
            log_msg(f"Attached gamepad watcher on {path} ({dev.name})")
            task = asyncio.create_task(poll_gamepad_path(path))
            def _on_poll_done(t, p_path=path):
                active_paths.discard(p_path)
                if not t.cancelled():
                    exc = t.exception()
                    if exc is not None:
                        log_msg(f"Gamepad poll crashed on {p_path}: {exc}")
            task.add_done_callback(_on_poll_done)

        elif any(k in caps for k in REMOTE_BACK_KEYS):
            active_paths.add(path)
            log_msg(f"Attached remote watcher on {path} ({dev.name})")
            task = asyncio.create_task(watch_remote(dev))
            task.add_done_callback(lambda _: active_paths.discard(path))
        else:
            dev.close()
    except Exception:
        pass


async def main():
    """Attach all currently connected input devices and monitor /dev/input for hotplugging."""
    active_paths = set()

    for path in evdev.list_devices():
        try_attach_device(path, active_paths)

    libc = ctypes.CDLL("libc.so.6", use_errno=True)
    fd = libc.inotify_init1(IN_NONBLOCK)
    libc.inotify_add_watch(fd, b"/dev/input", IN_CREATE | IN_ATTRIB)

    loop = asyncio.get_running_loop()

    def on_inotify_event():
        try:
            data = os.read(fd, 4096)
        except BlockingIOError:
            return

        idx = 0
        while idx < len(data):
            _, _, _, name_len = struct.unpack_from("iIII", data, idx)
            idx += 16
            name = data[idx : idx + name_len].rstrip(b"\x00").decode("utf-8", errors="ignore")
            idx += name_len

            if name.startswith("event"):
                path = f"/dev/input/{name}"
                loop.call_later(0.25, try_attach_device, path, active_paths)

    loop.add_reader(fd, on_inotify_event)
    try:
        await asyncio.Event().wait()
    finally:
        loop.remove_reader(fd)
        os.close(fd)


if __name__ == "__main__":
    asyncio.run(main())