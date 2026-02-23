#!/usr/bin/env python3
"""
System Health Check Demo (offline-friendly)

A small CLI that runs basic health checks and exits with status codes:
  0 = OK
  2 = WARN
  3 = FAIL

Checks included:
- Disk free percentage (current drive)
- Optional HTTP GET to a URL
- Optional file existence check

Designed as a portfolio-friendly example: clear I/O, JSON output, testable logic.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


STATUS_OK = "ok"
STATUS_WARN = "warn"
STATUS_FAIL = "fail"

EXIT_OK = 0
EXIT_WARN = 2
EXIT_FAIL = 3


@dataclass
class CheckResult:
    name: str
    status: str  # ok|warn|fail
    message: str
    meta: Dict[str, Any]


def _now_iso() -> str:
    # keep it simple and portable (local time)
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def get_disk_free_pct(path: str) -> float:
    usage = shutil.disk_usage(path)
    if usage.total <= 0:
        return 0.0
    return (usage.free / usage.total) * 100.0


def check_disk(min_free_pct: float, path: str = ".") -> CheckResult:
    pct = get_disk_free_pct(path)
    meta = {"path": os.path.abspath(path), "free_pct": round(pct, 2), "min_free_pct": float(min_free_pct)}
    if pct < min_free_pct:
        return CheckResult("disk_free", STATUS_FAIL, f"Disk free {pct:.2f}% is below {min_free_pct:.2f}%.", meta)
    if pct < (min_free_pct + 5.0):
        return CheckResult("disk_free", STATUS_WARN, f"Disk free {pct:.2f}% is close to the threshold.", meta)
    return CheckResult("disk_free", STATUS_OK, f"Disk free {pct:.2f}%.", meta)


def default_fetch(url: str, timeout: float) -> Tuple[int, float]:
    """
    Returns (status_code, duration_ms). Raises on network errors.
    """
    start = time.time()
    req = Request(url, headers={"User-Agent": "health-check-demo/1.0"})
    with urlopen(req, timeout=timeout) as resp:
        code = getattr(resp, "status", 200)
        # read a small chunk to ensure body is reachable
        resp.read(256)
    dur_ms = (time.time() - start) * 1000.0
    return int(code), float(dur_ms)


def check_url(url: str, timeout: float, fetch: Callable[[str, float], Tuple[int, float]] = default_fetch) -> CheckResult:
    meta: Dict[str, Any] = {"url": url, "timeout": float(timeout)}
    try:
        code, dur_ms = fetch(url, timeout)
        meta["status_code"] = code
        meta["duration_ms"] = round(dur_ms, 2)
        if 200 <= code < 300:
            return CheckResult("http_get", STATUS_OK, f"HTTP {code} in {dur_ms:.0f}ms.", meta)
        if 300 <= code < 500:
            return CheckResult("http_get", STATUS_WARN, f"HTTP {code} (non-2xx).", meta)
        return CheckResult("http_get", STATUS_FAIL, f"HTTP {code} (server error).", meta)
    except HTTPError as e:
        meta["error"] = f"HTTPError {getattr(e, 'code', '')}".strip()
        return CheckResult("http_get", STATUS_FAIL, f"HTTP error: {e}.", meta)
    except URLError as e:
        meta["error"] = "URLError"
        return CheckResult("http_get", STATUS_FAIL, f"Network error: {e}.", meta)
    except Exception as e:
        meta["error"] = type(e).__name__
        return CheckResult("http_get", STATUS_FAIL, f"Unexpected error: {e}.", meta)


def check_file_exists(path: str) -> CheckResult:
    exists = os.path.exists(path)
    meta = {"path": os.path.abspath(path), "exists": bool(exists)}
    if exists:
        return CheckResult("file_exists", STATUS_OK, "File exists.", meta)
    return CheckResult("file_exists", STATUS_WARN, "File not found.", meta)


def summarize(results: List[CheckResult]) -> Tuple[str, int]:
    # worst status wins
    worst = STATUS_OK
    for r in results:
        if r.status == STATUS_FAIL:
            worst = STATUS_FAIL
            break
        if r.status == STATUS_WARN:
            worst = STATUS_WARN

    if worst == STATUS_OK:
        return worst, EXIT_OK
    if worst == STATUS_WARN:
        return worst, EXIT_WARN
    return worst, EXIT_FAIL


def run_checks(
    min_disk_free_pct: float,
    url: Optional[str],
    timeout: float,
    file_path: Optional[str],
) -> Dict[str, Any]:
    results: List[CheckResult] = []
    results.append(check_disk(min_disk_free_pct))

    if url:
        results.append(check_url(url, timeout))

    if file_path:
        results.append(check_file_exists(file_path))

    overall_status, exit_code = summarize(results)

    payload = {
        "status": overall_status,
        "exit_code": exit_code,
        "timestamp": _now_iso(),
        "checks": [
            {"name": r.name, "status": r.status, "message": r.message, "meta": r.meta}
            for r in results
        ],
    }
    return payload


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="System health check demo (CLI).")
    p.add_argument("--json", action="store_true", help="Print results as JSON.")
    p.add_argument("--min-disk-free-pct", type=float, default=8.0, help="Fail if disk free percent is below this threshold.")
    p.add_argument("--url", type=str, default="", help="Optional URL to check via HTTP GET.")
    p.add_argument("--timeout", type=float, default=3.0, help="HTTP timeout in seconds (when --url is set).")
    p.add_argument("--file", type=str, default="", help="Optional file path to check for existence.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    url = args.url.strip() or None
    fpath = args.file.strip() or None

    payload = run_checks(
        min_disk_free_pct=float(args.min_disk_free_pct),
        url=url,
        timeout=float(args.timeout),
        file_path=fpath,
    )

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Status: {payload['status']} (exit={payload['exit_code']})")
        for c in payload["checks"]:
            print(f"- {c['name']}: {c['status']} — {c['message']}")
    return int(payload["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
