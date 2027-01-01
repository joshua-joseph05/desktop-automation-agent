"""Command line for the recorder test.

    python -m load_test run -- <command>    measure a program until Ctrl+C
    python -m load_test run                 measure only the Mac (baseline day)
    python -m load_test summary <file>      show the report for a past run
"""

import argparse
import signal
from datetime import datetime
from pathlib import Path

from load_test import measure, summary

RESULTS = Path(__file__).parent.parent / "results"  # ignored by Git


def stop(signum, frame):
    """Treat closing the terminal like Ctrl+C, so the program is always stopped."""
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(prog="python -m load_test")
    actions = parser.add_subparsers(dest="action", required=True)
    run = actions.add_parser("run", help="measure a program, or only the Mac")
    run.add_argument("--interval", type=float, default=10, help="seconds between samples")
    run.add_argument("command", nargs="*", help="program to measure, after --")
    show = actions.add_parser("summary", help="show the report for a past run")
    show.add_argument("file")
    args = parser.parse_args()

    if args.action == "summary":
        print(summary.report(summary.load(args.file)))
        return 0
    if args.interval <= 0:
        parser.error("--interval must be more than 0")

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    RESULTS.mkdir(exist_ok=True)
    kind = "run" if args.command else "baseline"
    file = RESULTS / f"{kind}-{datetime.now():%Y-%m-%d-%H%M%S}.csv"
    print(f"Measuring. Press Ctrl+C to stop.\nSaving to {file}", flush=True)
    exit_code = measure.run(args.command, file, args.interval)
    print("\n" + summary.report(summary.load(file)))
    if exit_code is not None:
        print(f"\nThe program stopped by itself (exit code {exit_code}).")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
