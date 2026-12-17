#!/usr/bin/env python3
"""Build clean hourly JSON time series from the timestamped FTP backups."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

BACKUP_DIR = Path("backups")
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

SENSORS = {
    "industrie": "10344Gruwas_Industrie.xlt",
    "wald": "10345Gruwas_Wald.xlt",
}


def backup_stamp(path: Path) -> datetime:
    match = re.match(r"(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})_", path.name)
    if not match:
        return datetime.min
    return datetime.strptime(match.group(1), "%Y-%m-%d_%H-%M-%S")


def build_series(suffix: str) -> list[dict]:
    # Newer snapshots win when the same hourly timestamp occurs more than once.
    latest: dict[str, dict] = {}
    files = sorted(BACKUP_DIR.glob(f"*_{suffix}"), key=backup_stamp)
    for path in files:
        stamp = backup_stamp(path)
        try:
            lines = path.read_text(encoding="utf-8-sig").splitlines()
        except UnicodeDecodeError:
            lines = path.read_text(encoding="cp1252").splitlines()
        for line_number, line in enumerate(lines, start=1):
            parts = re.split(r"\s+", line.strip())
            if len(parts) < 4:
                continue
            try:
                dt = datetime.strptime(f"{parts[0]} {parts[1]}", "%d.%m.%Y %H:%M:%S")
                temperature = float(parts[2].replace(",", "."))
                water_level = float(parts[3].replace(",", "."))
            except (ValueError, IndexError):
                print(f"Übersprungen: {path}:{line_number}: {line!r}")
                continue
            key = dt.isoformat(timespec="seconds")
            # Keep the version from the latest backup containing this timestamp.
            if key not in latest or stamp >= latest[key]["_backup_stamp"]:
                latest[key] = {
                    "timestamp": key,
                    "temperature_c": temperature,
                    "water_level_m": water_level,
                    "_backup_stamp": stamp,
                }

    records = sorted(latest.values(), key=lambda row: row["timestamp"])
    for row in records:
        row.pop("_backup_stamp", None)
    return records


def main() -> None:
    for site, filename in SENSORS.items():
        records = build_series(filename)
        output = DATA_DIR / f"{site}.json"
        output.write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"{site}: {len(records)} stündliche Messwerte -> {output}")


if __name__ == "__main__":
    main()
