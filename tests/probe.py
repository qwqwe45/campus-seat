#!/usr/bin/env python3
"""Collect client-side request successes and latencies for a lab-only target."""
import argparse
import csv
from datetime import datetime, timezone
import ipaddress
import json
from pathlib import Path
import ssl
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("certificate", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--duration", type=int, default=150)
    parser.add_argument("--interval", type=float, default=0.5)
    args = parser.parse_args()
    url = urlsplit(args.base)
    if (url.scheme != "https" or not url.hostname or
        not ipaddress.IPv4Address(url.hostname).is_private or
        url.path or url.query or url.fragment or url.username):
        parser.error("Use the HTTPS private IP of your own edge VM")
    if args.duration <= 0 or args.interval <= 0:
        parser.error("Use a positive duration and interval")
    context = ssl.create_default_context(cafile=str(args.certificate))
    with urlopen(f"{args.base}/healthz", context=context, timeout=3) as health:
        if health.status != 200 or health.headers.get("X-Lab-Edge") != "CampusSeat":
            parser.error("Target did not identify itself as the CampusSeat lab")
    stop = time.monotonic() + args.duration
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("utc", "status", "valid", "elapsed_ms", "cache", "backend"))
        while time.monotonic() < stop:
            start = time.monotonic()
            utc = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
            status, valid, cache, backend = 0, False, "", ""
            try:
                with urlopen(f"{args.base}/api/rooms", context=context, timeout=3) as response:
                    status = response.status
                    cache = response.headers.get("X-Cache", "")
                    record = json.load(response)
                    backend = record.get("instance", "")
                    valid = status == 200 and bool(record.get("rooms"))
            except HTTPError as error:
                status = error.code
                error.close()
            except (URLError, TimeoutError, ValueError):
                pass
            writer.writerow((utc, status, int(valid), round((time.monotonic() - start) * 1000, 1), cache, backend))
            output.flush()
            time.sleep(max(0, args.interval - (time.monotonic() - start)))


if __name__ == "__main__":
    main()
