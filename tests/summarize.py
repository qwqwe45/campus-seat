#!/usr/bin/env python3
"""Read probe CSV and report the measured request SLI, p95 and cache hit ratio."""
import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path
from statistics import median


def report(path, start=None, end=None):
    with path.open(newline="") as file:
        rows = [
            row for row in csv.DictReader(file)
            if (start is None or datetime.fromisoformat(row["utc"]) >= start)
            and (end is None or datetime.fromisoformat(row["utc"]) <= end)
        ]
    if not rows:
        return {"requests": 0}
    good = [row for row in rows if row["valid"] == "1"]
    times = sorted(float(row["elapsed_ms"]) for row in good)
    eligible = [row for row in rows if row["cache"]]
    return {
        "requests": len(rows),
        "successful": len(good),
        "failures": len(rows) - len(good),
        "availability_pct": round(100 * len(good) / len(rows), 3),
        "p50_ms_successful": median(times) if times else None,
        "p95_ms_successful": times[math.ceil(len(times) * 0.95) - 1] if times else None,
        "cache_hit_pct": round(100 * sum(row["cache"] == "HIT" for row in eligible) / len(eligible), 3)
        if eligible else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--from-utc", type=datetime.fromisoformat)
    parser.add_argument("--to-utc", type=datetime.fromisoformat)
    args = parser.parse_args()
    print(json.dumps(report(args.csv, args.from_utc, args.to_utc), indent=2))
