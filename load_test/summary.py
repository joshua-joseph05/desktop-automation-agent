"""Turn a results file into a short report and compare it with the limits."""

import csv

MAX_CPU_PERCENT = 5  # average, where 100 means one full core
MAX_MEMORY_MB = 300  # highest value seen
FULL_TEST_HOURS = 6
SLEEP_GAP_SECONDS = 5


def load(results_file):
    """Read the results file, turning numbers into floats and blanks into None."""
    with open(results_file, newline="") as file:
        return [
            {k: v if k == "time" else float(v) if v else None for k, v in row.items()}
            for row in csv.DictReader(file)
        ]


def battery_drain_per_hour(rows):
    """Return battery percent used per hour, or None if never on battery.

    Skips time spent charging or asleep.
    """
    drop = seconds = 0
    for before, after in zip(rows, rows[1:]):
        awake = after["awake_seconds"] - before["awake_seconds"]
        slept = after["wall_seconds"] - before["wall_seconds"] - awake
        if before["plugged_in"] == 0 and after["plugged_in"] == 0 and slept < SLEEP_GAP_SECONDS:
            drop += before["battery_percent"] - after["battery_percent"]
            seconds += awake
    return drop / seconds * 3600 if seconds else None


def summarize(rows):
    """Return the key figures. Program figures are missing for a baseline run."""
    last = rows[-1]
    result = {
        "hours": last["awake_seconds"] / 3600,
        "mac_cpu_percent": sum(r["mac_cpu_percent"] for r in rows) / len(rows),
        "peak_swap_mb": max(r["swap_mb"] for r in rows),
        "battery_per_hour": battery_drain_per_hour(rows),
    }
    if last["cpu_seconds"] is not None:
        memory = [r["memory_mb"] for r in rows]
        result["cpu_percent"] = last["cpu_seconds"] / last["awake_seconds"] * 100
        result["first_memory_mb"] = memory[0]
        result["last_memory_mb"] = memory[-1]
        result["peak_memory_mb"] = max(memory)
    return result


def report(rows):
    """Return the summary as text."""
    if not rows:
        return "No samples were taken. Let it run for longer than one interval."
    s = summarize(rows)
    lines = [f"Measured for {s['hours']:.2f} hours, not counting sleep."]
    if "cpu_percent" in s:
        cpu_ok = s["cpu_percent"] < MAX_CPU_PERCENT
        memory_ok = s["peak_memory_mb"] < MAX_MEMORY_MB
        lines += [
            "",
            "The program",
            f"  Average CPU:  {s['cpu_percent']:.1f}% of one core "
            f"(limit {MAX_CPU_PERCENT}%)  {'OK' if cpu_ok else 'OVER'}",
            f"  Peak memory:  {s['peak_memory_mb']:.0f} MB "
            f"(limit {MAX_MEMORY_MB} MB)  {'OK' if memory_ok else 'OVER'}",
            f"  Memory trend: {s['first_memory_mb']:.0f} MB at the start, "
            f"{s['last_memory_mb']:.0f} MB at the end",
        ]
    battery = s["battery_per_hour"]
    lines += [
        "",
        "The whole Mac",
        f"  Average CPU:  {s['mac_cpu_percent']:.1f}% of all cores",
        f"  Peak swap:    {s['peak_swap_mb']:.0f} MB",
        "  Battery:      "
        + ("not measured (always plugged in)" if battery is None else f"{battery:.1f}% per hour"),
    ]
    if s["hours"] < FULL_TEST_HOURS:
        lines += ["", f"Too short to decide on: the full test needs {FULL_TEST_HOURS}+ hours."]
    return "\n".join(lines)
