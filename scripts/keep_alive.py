#!/usr/bin/env python3
"""Standalone 24/7 Keep-Alive Pinger for ReguLens AI on Render.

Can be run locally, in a background daemon, or inside a container to keep
Render web services awake by sending HTTP health pings every 10 minutes.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
import urllib.error
import urllib.request

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("keep_alive")


def ping(url: str, timeout: float = 30.0) -> int:
    clean_url = url.rstrip("/")
    if not any(clean_url.endswith(p) for p in ["/healthz", "/health", "/"]):
        clean_url = f"{clean_url}/healthz"

    req = urllib.request.Request(
        clean_url,
        headers={"User-Agent": "ReguLens-KeepAlive-Worker/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.getcode()
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception as exc:
        logger.warning("Ping failed for %s: %s", clean_url, exc)
        return 0


def run_loop(urls: list[str], interval_seconds: int) -> None:
    logger.info(
        "Starting 24/7 keep-alive loop. Interval: %d seconds. Targets: %s",
        interval_seconds,
        urls,
    )
    while True:
        for url in urls:
            status = ping(url)
            logger.info("Pinged %s -> Status: %s", url, status)
        time.sleep(interval_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description="24/7 Keep-Alive pinger for Render instances.")
    parser.add_argument("urls", nargs="+", help="URL(s) to ping (e.g. https://regulens-api.onrender.com)")
    parser.add_argument("--interval", type=int, default=600, help="Interval in seconds (default: 600s / 10m)")
    parser.add_argument("--once", action="store_true", help="Ping once and exit")

    args = parser.parse_args()

    if args.once:
        all_ok = True
        for url in args.urls:
            status = ping(url)
            logger.info("Pinged %s -> Status: %s", url, status)
            if status < 200 or status >= 400:
                all_ok = False
        sys.exit(0 if all_ok else 1)

    try:
        run_loop(args.urls, args.interval)
    except KeyboardInterrupt:
        logger.info("Keep-alive loop stopped by user.")


if __name__ == "__main__":
    main()
