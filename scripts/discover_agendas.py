#!/usr/bin/env python3
"""Discover links in prioritized official agendas; review only, never auto-publish."""
import json
import re

from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo
from urllib.parse import quote, unquote
if __package__:
    from .import_events import Fetcher, clean, cls, parse_html
else:
    from import_events import Fetcher, clean, cls, parse_html

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"bibliotecas.xunta.gal", "ovellocarceredelugo.gal", "www.ovellocarceredelugo.gal"}
KEYWORDS = re.compile(r"obradoir|taller|curso|actividade|contacont|lectura|programaci[oó]n|axenda|agenda|cer[aá]mica|artesan", re.I)

def provincial(doc, url, today):
    rows = doc.xpath('//article[contains(concat(" ", normalize-space(@class), " "), " node--type-event ")]')
    if not rows:
        raise ValueError("No provincial event articles found")
    links = {}
    for row in rows:
        path = row.get("about", "")
        titles = cls(row, "field--name-title")
        if not re.fullmatch(r"/(?:gl|es)/node/[0-9]+", path) or len(titles) != 1:
            raise ValueError("Unexpected provincial event markup")
        href = urljoin(url, path)
        dates = [clean(t.text_content()) for t in row.xpath(".//time[@datetime]")]
        links[href] = {"title": clean(titles[0].text_content()), "url": href,
                       "displayed_dates": dates, "calendar_values": row.xpath(".//time/@datetime")}
    return list(links.values())


def sarria(doc, url, today):
    links = {}
    recognized = False
    for anchor in doc.xpath('//a[@href and @title]'):
        path = unquote(anchor.get("href"))
        match = re.fullmatch(r"/gl/turismo/que-facer/ferias-festas-eventos/día/(\d{2}-\d{2}-\d{4})/\d+", path)
        if not match:
            continue
        recognized = True
        day = datetime.strptime(match[1], "%m-%d-%Y").date()
        label = anchor.get("title").strip()
        if day < today or label == "Non hai eventos":
            continue
        info = re.fullmatch(r"<strong>([1-9]\d*) eventos?</strong><br\s*/?>(.+)", label, re.I | re.S)
        if not info:
            raise ValueError("Unexpected Sarria event label")
        href = urljoin(url, quote(path))
        links[href] = {"title": clean(info[2]), "url": href, "day": day.isoformat(),
                       "listed_count": int(info[1])}
    if not recognized:
        raise ValueError("Sarria calendar missing")
    return list(links.values())


def lugo(doc, url, today):
    cells = doc.xpath('//td[starts-with(@id,"agenda-")]')
    if not cells:
        raise ValueError("Lugo calendar missing")
    links = []
    for cell in cells:
        day = datetime.strptime(cell.get("id"), "agenda-%Y-%m-%d").date()
        classes = cell.get("class", "").split()
        if day < today or "empty" in classes or "has-no-events" in classes:
            continue
        if "has-events" not in classes:
            raise ValueError("Unexpected Lugo calendar cell")
        links.append({"title": "Axenda municipal de Lugo", "day": day.isoformat(),
                      "url": url + "#" + cell.get("id")})
    return links


PARSERS = {"turismo.deputacionlugo.gal": provincial, "www.sarria.gal": sarria,
           "concellodelugo.gal": lugo}


def discover(fetch=None, sources=None, today=None):
    if sources is None:
        sources = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["candidates"]
    fetch = fetch or Fetcher(timeout=45)
    today = today or datetime.now(ZoneInfo("Europe/Madrid")).date()
    out = []
    for source in sources:
        if source.get("integration_strategy") != "daily_discovery_and_review":
            continue
        url = source["url"]
        record = {"source": source["name"], "url": url, "status": "error", "links": []}
        out.append(record)
        try:
            host = urlparse(url).hostname
            if host not in PARSERS and host not in ALLOWED:
                raise ValueError("Unsupported agenda host")
            doc = parse_html(fetch(url))
            if host in PARSERS:
                entries = PARSERS[host](doc, url, today)
                record.update(status="review_required" if entries else "empty", links=entries)
                continue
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
    return {"checked_on": datetime.now(ZoneInfo("Europe/Madrid")).isoformat(), "policy": "Discovery only. Verify date, location, official source and registration before publishing.", "sources": out}

if __name__ == "__main__":
    report = discover()
    (ROOT / "agenda-discovery.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps([{"source": x["source"], "status": x["status"], "links": len(x["links"]), "error": x.get("error")} for x in report["sources"]], ensure_ascii=False))
