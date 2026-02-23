# System Health Check Demo

A small, portfolio-friendly **CLI health check** that reports status and exits with meaningful codes.

## Exit codes
- `0` = OK
- `2` = WARN
- `3` = FAIL

## Checks
- Disk free percentage (current drive)
- Optional HTTP GET check (2xx = OK, 3xx/4xx = WARN, 5xx/errors = FAIL)
- Optional file existence check

## Quick start (Windows)
```bash
py health_check.py
py health_check.py --json
```

Check a URL:
```bash
py health_check.py --url https://example.com --timeout 3
```

Check a file exists:
```bash
py health_check.py --file examples/input.txt
```

## Example output
```text
Status: ok (exit=0)
- disk_free: ok — Disk free 42.13%.
```

## Development
Install dev dependencies:
```bash
py -m pip install -r requirements-dev.txt
```

Run tests:
```bash
py -m pytest
```

GitHub Actions runs the same tests on every push / PR.

## License
MIT
