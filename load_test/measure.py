"""Measure how much memory, CPU and battery a program uses while it runs.

Only performance numbers are collected. Nothing about what you do is recorded.
"""

import csv
import ctypes
import subprocess
import time
from datetime import datetime

import psutil

COLUMNS = [
    "time",  # clock time of the sample
    "wall_seconds",  # seconds since the start, including sleep
    "awake_seconds",  # seconds since the start, excluding sleep
    "cpu_seconds",  # total CPU time the program has used so far
    "memory_mb",  # the program's memory, as Activity Monitor counts it
    "mac_cpu_percent",  # CPU use of the whole Mac, 0-100
    "swap_mb",  # disk space the Mac is using as extra memory
    "battery_percent",
    "plugged_in",
]


class _Usage(ctypes.Structure):
    """Apple's rusage_info_v0: the layout proc_pid_rusage fills in."""

    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [
        (name, ctypes.c_uint64)
        for name in (
            "user_time", "system_time", "idle_wakeups", "interrupt_wakeups",
            "pageins", "wired_size", "resident_size", "phys_footprint",
            "start_time", "exit_time",
        )
    ]


_libproc = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)


def memory_mb(pid):
    """Return a program's memory in MB.

    psutil's usual figure drops when macOS compresses memory or moves it to
    disk, which would make a heavy program look light. This one does not.
    """
    usage = _Usage()
    if _libproc.proc_pid_rusage(pid, 0, ctypes.byref(usage)) != 0:
        raise OSError(ctypes.get_errno(), f"cannot read memory of process {pid}")
    return usage.phys_footprint / 1024**2


def take_sample(process, wall_start, awake_start):
    """Return one row of measurements. `process` is None for a baseline run."""
    row = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "wall_seconds": round(time.time() - wall_start, 1),
        # On macOS, monotonic time stops while the Mac is asleep.
        "awake_seconds": round(time.monotonic() - awake_start, 1),
        "mac_cpu_percent": psutil.cpu_percent(),
        "swap_mb": round(psutil.swap_memory().used / 1024**2),
    }
    if process is not None:
        cpu = process.cpu_times()
        row["cpu_seconds"] = round(cpu.user + cpu.system, 2)
        row["memory_mb"] = round(memory_mb(process.pid), 1)
    battery = psutil.sensors_battery()
    if battery is not None:
        row["battery_percent"] = battery.percent
        row["plugged_in"] = int(battery.power_plugged)
    return row


def run(command, results_file, interval=10):
    """Start `command` and sample it until it exits or you press Ctrl+C.

    With no command, only the whole Mac is measured (a baseline day).
    Returns the command's exit code, or None if you stopped it.
    """
    child = subprocess.Popen(command) if command else None
    try:
        process = psutil.Process(child.pid) if child else None
        wall_start, awake_start = time.time(), time.monotonic()
        psutil.cpu_percent()  # the first call only sets a starting point
        with open(results_file, "w", newline="") as file:
            writer = csv.DictWriter(file, COLUMNS)
            writer.writeheader()
            while True:
                if child:
                    try:
                        return child.wait(timeout=interval)
                    except subprocess.TimeoutExpired:
                        pass
                else:
                    time.sleep(interval)
                try:
                    writer.writerow(take_sample(process, wall_start, awake_start))
                except (psutil.Error, OSError) as error:
                    if child is None:
                        raise
                    # The program may be exiting right now; give it a moment.
                    try:
                        return child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        raise error
                file.flush()  # keep results even if the Mac shuts down
    except KeyboardInterrupt:
        return None
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
