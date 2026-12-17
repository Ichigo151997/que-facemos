#!/usr/bin/env python3
"""Import only explicitly confirmed RSS events with structured dates and locations.

The feed remains disabled until its endpoint and field mappings are validated.
"""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT / "events.json"
SOURCES = ROOT / "sources.json"

def safe_https(url):
    parsed = urlparse(url or "")
    return parsed.scheme == "https" and bool(parsed.hostname)

def import_events():
    config = json.loads(SOURCES.read_text(encoding="utf-8"))
    existing = json.loads(EVENTS.read_text(encoding="utf-8"))
    if not isinstance(existing, list):
        raise ValueError("events.json must be an array")
    seen = {(e.get("source_url"), e.get("date")) for e in existing}
    added = 0
    for source in config.get("sources", []):
        if source.get("type") != "rss" or source.get("status") != "validated":
            continue
        url = source.get("rss_url")
        if not safe_https(url):
            continue
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"QueFacemos/0.1"}), timeout=20) as response:
            xml = response.read(2_000_000)
        root = ET.fromstring(xml)
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            # Require validated source-specific ISO date, venue and town tags.
            day = (item.findtext("event_date") or "").strip()
            town = (item.findtext("town") or "").strip()
            venue = (item.findtext("venue") or "").strip()
            if not title or not safe_https(link) or not town or not venue or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
                continue
            try:
                if date.fromisoformat(day) < date.today():
                    continue
            except ValueError:
                continue
            if (link, day) in seen:
                continue
            existing.append({"title":{"gl":title,"es":title},"town":town,"venue":venue,"date":day,"category":"Cultura","audience":"adult","source_url":link,"verified":True,"verified_on":date.today().isoformat()})
            seen.add((link, day))
            added += 1
    if added:
        EVENTS.write_text(json.dumps(existing, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"Imported {added} verified events")
if __name__ == "__main__":
    import_events()
