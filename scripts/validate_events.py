#!/usr/bin/env python3
"""Validate published event records without fetching or modifying external data."""
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
records = json.loads((ROOT / "events.json").read_text(encoding="utf-8"))
errors = []
seen = set()
if not isinstance(records, list):
    errors.append("events.json must contain an array")
else:
    for i, event in enumerate(records):
        prefix = f"event[{i}]"
        if not isinstance(event, dict):
            errors.append(f"{prefix}: not an object")
            continue
        title = event.get("title")
        if not (isinstance(title, str) and title.strip() or isinstance(title, dict) and any(isinstance(v, str) and v.strip() for v in title.values())):
            errors.append(f"{prefix}: missing title")
        for field in ("town", "venue"):
            if not isinstance(event.get(field), str) or not event[field].strip():
                errors.append(f"{prefix}: missing {field}")
        try:
            date.fromisoformat(event["date"])
        except (ValueError, KeyError, TypeError):
            errors.append(f"{prefix}: invalid ISO date")
        url = event.get("source_url", "")
        parsed = urlparse(url) if isinstance(url, str) else urlparse("")
        if parsed.scheme != "https" or not parsed.hostname:
            errors.append(f"{prefix}: invalid source URL")
        if event.get("verified") is not True:
            errors.append(f"{prefix}: not verified")
        key = (url, event.get("date"))
        if key in seen:
            errors.append(f"{prefix}: duplicate source/date")
        seen.add(key)
print(f"Checked {len(records) if isinstance(records, list) else 0} events: {len(errors)} errors")
for error in errors:
    print(error, file=sys.stderr)
sys.exit(bool(errors))
