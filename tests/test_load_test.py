import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

from load_test import measure, summary


def row(seconds, slept=0, **values):
    """Build one sample taken `seconds` after the start."""
    base = {
        "awake_seconds": seconds, "wall_seconds": seconds + slept,
        "cpu_seconds": None, "memory_mb": None, "mac_cpu_percent": 10.0,
        "swap_mb": 0.0, "battery_percent": 100.0, "plugged_in": 1.0,
    }
    return base | values


class MeasureTests(unittest.TestCase):
    def run_program(self, code, interval=0.5):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "results.csv"
            exit_code = measure.run([sys.executable, "-c", code], file, interval)
            return exit_code, summary.load(file)

    def test_busy_program_uses_about_one_core(self):
        _, rows = self.run_program("import time\nend=time.time()+3\nwhile time.time()<end: pass")
        self.assertGreater(summary.summarize(rows)["cpu_percent"], 70)
        self.assertLess(summary.summarize(rows)["cpu_percent"], 110)

    def test_idle_program_uses_almost_nothing(self):
        _, rows = self.run_program("import time; time.sleep(3)")
        self.assertLess(summary.summarize(rows)["cpu_percent"], 10)

    def test_memory_rises_by_the_amount_allocated(self):
        before = measure.memory_mb(os.getpid())
        block = bytearray(os.urandom(100 * 1024**2))
        rise = measure.memory_mb(os.getpid()) - before
        self.assertGreaterEqual(len(block), 100 * 1024**2)
        self.assertGreater(rise, 90)

    def test_reports_exit_code_when_program_crashes(self):
        exit_code, _ = self.run_program("raise SystemExit(3)")
        self.assertEqual(exit_code, 3)

    def test_baseline_has_no_program_figures(self):
        result = measure.take_sample(None, time.time(), time.monotonic())
        self.assertNotIn("cpu_seconds", result)
        self.assertNotIn("memory_mb", result)


class SummaryTests(unittest.TestCase):
    def test_battery_ignores_charging_and_sleep(self):
        rows = [
            row(0, battery_percent=100.0, plugged_in=0.0),
            row(1800, battery_percent=95.0, plugged_in=0.0),
            row(1810, slept=3600, battery_percent=80.0, plugged_in=0.0),
            row(3610, slept=3600, battery_percent=90.0, plugged_in=1.0),
        ]
        self.assertAlmostEqual(summary.battery_drain_per_hour(rows), 10)

    def test_battery_is_none_when_always_plugged_in(self):
        self.assertIsNone(summary.battery_drain_per_hour([row(0), row(10)]))

    def test_report_marks_figures_over_the_limit(self):
        rows = [row(10, cpu_seconds=1.0, memory_mb=100.0), row(100, cpu_seconds=10.0, memory_mb=400.0)]
        text = summary.report(rows)
        self.assertIn("10.0% of one core (limit 5%)  OVER", text)
        self.assertIn("400 MB (limit 300 MB)  OVER", text)

    def test_report_handles_no_samples(self):
        self.assertIn("No samples", summary.report([]))


if __name__ == "__main__":
    unittest.main()
