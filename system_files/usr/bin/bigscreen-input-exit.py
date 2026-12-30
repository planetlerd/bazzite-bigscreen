#!/usr/bin/env python3
import asyncio
import ctypes
import os
import signal
import struct
import evdev
from evdev import ecodes

# Controller chords
GAMEPAD_CHORD = {ecodes.BTN_SELECT, ecodes.BTN_START}

# TV Remote Back/Exit keys (HDMI-CEC, IR, 2.4GHz remotes)
REMOTE_BACK_KEYS = {ecodes.KEY_BACK, ecodes.KEY_EXIT}

# Unified hold durations (seconds)
HOLD_CLOSE_SEC = 1.5
HOLD_KILL_SEC = 3.0

# Protected system processes that must never be force-killed
PROTECTED_PROCS = {"plasmashell", "kwin_wayland", "systemd", "sddm", "Xwayland", "steam"}

# Notification tag ID so updates replace the active toast cleanly
NOTIFY_REPLACE_ID = 9910

# Native Linux inotify constants
IN_CREATE = 0x00000100
IN_ATTRIB = 0x00000004
IN_NONBLOCK = 0o4000


async def run_cmd(*args: str) -> str:
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    stdout, _ = await proc.communicate()
    return stdout.decode("utf-8", errors="ignore").strip()


async def notify(summary: str, body: str = "", expire_ms: int = 2500):
    args = [
        "notify-send",
        "-a",
        "Bigscreen Input Exit",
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
        pass


async def get_active_window_info() -> tuple[str, int | None, str]:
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
    except Exception:
        pass

    return win_id, pid, proc_name


async def close_active_window():
    win_id, _, proc_name = await get_active_window_info()
    if not win_id:
        return
    await run_cmd("kdotool", "windowclose", win_id)
    label = proc_name or f"window {win_id}"
    await notify("Closing Active Window", label, expire_ms=2000)


async def kill_active_window():
    win_id, pid, proc_name = await get_active_window_info()
    if not win_id or pid is None or pid <= 1:
        return

    try:
        if proc_name == "steamwebhelper":
            await close_active_window()
            return

        if proc_name in PROTECTED_PROCS:
            await notify("Protected Process Skipped", f"{proc_name} (PID {pid})", expire_ms=2500)
            return

        os.kill(pid, signal.SIGKILL)
        label = f"{proc_name} (PID {pid})" if proc_name else f"PID {pid}"
        await notify("Force-Killed Active App", label, expire_ms=2500)
    except Exception:
        pass


async def poll_gamepad_path(path: str):
    """
    Open gamepad event nodes briefly to read queued EV_KEY events and close
    between polls so plasma-bigscreen-inputhandler does not treat the controller
    as suppressed by another persistent process.
    """
    pressed = set()
    close_task = None
    kill_task = None
    closed = False
    killed = False

    async def delayed_close():
        nonlocal closed
        await asyncio.sleep(HOLD_CLOSE_SEC)
        if not closed and not killed:
            closed = True
            await close_active_window()

    async def delayed_kill():
        nonlocal killed
        await asyncio.sleep(HOLD_KILL_SEC)
        if not killed:
            killed = True
            await kill_active_window()

    try:
        while True:
            try:
                dev = evdev.InputDevice(path)
            except OSError:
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
                            if GAMEPAD_CHORD.issubset(pressed) and close_task is None and kill_task is None:
                                closed = False
                                killed = False
                                close_task = asyncio.create_task(delayed_close())
                                kill_task = asyncio.create_task(delayed_kill())
                                await notify(
                                    "Select + Start Held",
                                    f"Hold {HOLD_CLOSE_SEC:.1f}s to close window; hold {HOLD_KILL_SEC:.1f}s to force-kill",
                                    expire_ms=3100,
                                )

                        elif event.value == 0:
                            pressed.discard(event.code)
                            if not GAMEPAD_CHORD.issubset(pressed):
                                if close_task is not None:
                                    close_task.cancel()
                                    close_task = None
                                if kill_task is not None:
                                    kill_task.cancel()
                                    kill_task = None

                    dev.close()
                    dev = None
                    await asyncio.sleep(0.05)
                    dev = evdev.InputDevice(path)
            except OSError:
                return
            finally:
                if dev is not None:
                    try:
                        dev.close()
                    except Exception:
                        pass
    finally:
        if close_task:
            close_task.cancel()
        if kill_task:
            kill_task.cancel()


async def watch_remote(device: evdev.InputDevice):
    close_task = None
    kill_task = None
    active_key = None
    closed = False
    killed = False

    async def delayed_close():
        nonlocal closed
        await asyncio.sleep(HOLD_CLOSE_SEC)
        if not closed and not killed:
            closed = True
            await close_active_window()

    async def delayed_kill():
        nonlocal killed
        await asyncio.sleep(HOLD_KILL_SEC)
        if not killed:
            killed = True
            await kill_active_window()

    try:
        async for event in device.async_read_loop():
            if event.type != ecodes.EV_KEY or event.code not in REMOTE_BACK_KEYS:
                continue

            if event.value == 1 and active_key is None:
                active_key = event.code
                closed = False
                killed = False
                close_task = asyncio.create_task(delayed_close())
                kill_task = asyncio.create_task(delayed_kill())
                await notify(
                    "Back / Exit Held",
                    f"Hold {HOLD_CLOSE_SEC:.1f}s to close window; hold {HOLD_KILL_SEC:.1f}s to force-kill",
                    expire_ms=3100,
                )

            elif event.value == 0 and event.code == active_key:
                if close_task:
                    close_task.cancel()
                if kill_task:
                    kill_task.cancel()
                close_task = None
                kill_task = None
                active_key = None
    except OSError:
        pass
    finally:
        if close_task:
            close_task.cancel()
        if kill_task:
            kill_task.cancel()
        device.close()


def try_attach_device(path: str, active_paths: set):
    if path in active_paths or not path.startswith("/dev/input/event"):
        return
    try:
        dev = evdev.InputDevice(path)
        name_lower = (dev.name or "").lower()
        # Skip virtual devices created by plasma-bigscreen-inputhandler to prevent double triggers
        if "plasma" in name_lower or "virtual" in name_lower:
            dev.close()
            return

        caps = dev.capabilities().get(ecodes.EV_KEY, [])
        if ecodes.BTN_START in caps and ecodes.BTN_SELECT in caps:
            dev.close()
            active_paths.add(path)
            task = asyncio.create_task(poll_gamepad_path(path))
            task.add_done_callback(lambda _: active_paths.discard(path))
        elif any(k in caps for k in REMOTE_BACK_KEYS):
            active_paths.add(path)
            task = asyncio.create_task(watch_remote(dev))
            task.add_done_callback(lambda _: active_paths.discard(path))
        else:
            dev.close()
    except Exception:
        pass


async def main():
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

