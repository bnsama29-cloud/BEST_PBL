"""Preserve ESP32 serial lines verbatim and timestamp their receipt."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import time

import serial


def record_serial(
    port: str,
    raw_path: Path,
    timestamp_path: Path,
    *,
    duration_hours: float = 24.0,
    baud: int = 115200,
) -> int:
    if duration_hours <= 0:
        raise ValueError("Recording duration must be positive")
    if raw_path.resolve() == timestamp_path.resolve():
        raise ValueError("Raw capture and timestamp sidecar must use different files")

    raw_path.parent.mkdir(parents=True, exist_ok=True)
    timestamp_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + duration_hours * 3600
    sequence = 0

    with raw_path.open("wb") as raw_file, timestamp_path.open(
        "w", newline="", encoding="utf-8"
    ) as timestamp_file:
        timestamps = csv.writer(timestamp_file)
        timestamps.writerow(("sequence", "received_at_utc", "raw_byte_count"))
        timestamp_file.flush()

        with serial.serial_for_url(port, baudrate=baud, timeout=1.0) as connection:
            while time.monotonic() < deadline:
                raw_line = connection.readline()
                if not raw_line:
                    continue
                raw_file.write(raw_line)
                raw_file.flush()
                sequence += 1
                timestamps.writerow(
                    (
                        sequence,
                        datetime.now(timezone.utc).isoformat(),
                        len(raw_line),
                    )
                )
                timestamp_file.flush()

    return sequence


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Record raw ESP32 JSON lines without parsing or modifying them."
    )
    parser.add_argument("--port", required=True, help="Serial port, e.g. COM3")
    parser.add_argument("--raw", required=True, type=Path, help="Raw JSONL output path")
    parser.add_argument(
        "--timestamps",
        required=True,
        type=Path,
        help="Separate CSV path for UTC receipt timestamps",
    )
    parser.add_argument("--duration-hours", type=float, default=24.0)
    parser.add_argument("--baud", type=int, default=115200)
    args = parser.parse_args()

    count = record_serial(
        args.port,
        args.raw,
        args.timestamps,
        duration_hours=args.duration_hours,
        baud=args.baud,
    )
    print(f"Recorded {count} serial lines to {args.raw}")
    print(f"Receipt timestamps written to {args.timestamps}")


if __name__ == "__main__":
    main()
