#!/usr/bin/env python3
"""Check candidate sources without publishing unverified events."""
import json
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sources = json.loads((root / "sources.json").read_text(encoding="utf-8"))
report = {"checked_at": datetime.now(timezone.utc).isoformat(), "results": []}
for source in sources.get("candidates", []):
    url = source.get("rss_url") or source.get("url")
    if not url:
        report["results"].append({"name": source["name"], "status": "manual_integration_required"})
        continue
    result = {"name": source["name"], "url": url}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "QueFacemosSourceMonitor/0.1"})
        with urllib.request.urlopen(request, timeout=15) as response:
            data = response.read(2_000_000)
            content_type = response.headers.get("Content-Type", "")
            result["http_status"] = response.status
            result["content_type"] = content_type
            if source.get("rss_url"):
                parsed = ET.fromstring(data)
                result["status"] = "feed_reachable" if parsed.tag.lower().endswith(("rss", "feed")) else "unexpected_xml"
            else:
                result["status"] = "page_reachable"
    except (urllib.error.URLError, TimeoutError, ValueError, ET.ParseError, OSError) as exc:
        result["status"] = "error"
        result["error"] = str(exc)[:250]
    report["results"].append(result)
(root / "source-health.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
