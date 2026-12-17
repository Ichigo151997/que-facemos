#!/usr/bin/env python3
"""Discover links in prioritized official agendas; review only, never auto-publish."""
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"bibliotecas.xunta.gal", "ovellocarceredelugo.gal", "www.ovellocarceredelugo.gal"}
KEYWORDS = re.compile(r"obradoir|taller|curso|actividade|contacont|lectura|programaci[oó]n|axenda|agenda|cer[aá]mica|artesan", re.I)

def discover(fetch=None):
    sources = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    out = []
    for source in sources["candidates"]:
        if source.get("integration_strategy") != "daily_discovery_and_review":
            continue
        url = source["url"]
        record = {"source": source["name"], "url": url, "status": "error", "links": []}
        try:
            if fetch is None:
                request = urllib.request.Request(url, headers={"User-Agent": "QueFacemos/1.0 (public event agenda)"})
                with urllib.request.urlopen(request, timeout=20) as response:
                    data = response.read(2_000_000)
            else:
                data = fetch(url)
            doc = html.fromstring(data)
            links = {}
            for a in doc.xpath("//a[@href]"):
                title = " ".join(a.text_content().split())
                href = urljoin(url, a.get("href"))
                parsed = urlparse(href)
                if parsed.scheme != "https" or parsed.hostname not in ALLOWED:
                    continue
                if KEYWORDS.search(title + " " + parsed.path):
                    links[href] = {"title": title[:180], "url": href}
            record.update(status="review_required", links=list(links.values())[:100])
        except Exception as exc:
            record["error"] = str(exc)[:200]
        out.append(record)
    return {"checked_on": datetime.now(ZoneInfo("Europe/Madrid")).isoformat(), "policy": "Discovery only. Verify date, location, official source and registration before publishing.", "sources": out}

if __name__ == "__main__":
    report = discover()
    (ROOT / "agenda-discovery.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps([{"source": x["source"], "status": x["status"], "links": len(x["links"])} for x in report["sources"]], ensure_ascii=False))
