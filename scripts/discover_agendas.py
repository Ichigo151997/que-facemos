#!/usr/bin/env python3
"""Discover links in prioritized official agendas; review only, never auto-publish."""
import json
import re
from urllib.error import URLError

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

def calendar_warnings(values, labels):
    """Preserve both representations and flag conflicts without guessing corrections."""
    if len(values) not in (1, 2):
        return ["Missing or ambiguous calendar dates"]
    try:
        dates = [datetime.fromisoformat(value.replace("Z", "+00:00")) for value in values]
        if any(value.tzinfo is None for value in dates):
            return ["Missing time zone"]
        warnings = []
        if dates[-1] < dates[0]:
            warnings.append("End precedes start")
        for value, label in zip(dates, labels):
            visible = re.search(r"\d{2}/\d{2}/\d{4} - \d{2}:\d{2}", label)
            local = value.astimezone(ZoneInfo("Europe/Madrid"))
            if not visible or local.strftime("%d/%m/%Y - %H:%M") != visible[0]:
                warnings.append("Visible date or time differs from Madrid calendar value")
                break
        return warnings
    except (ValueError, OverflowError):
        return ["Invalid calendar date"]


def fetch_agenda(fetch, url):
    """Allow one extra attempt for a municipal timeout, never for HTTP denials."""
    try:
        return fetch(url)
    except (TimeoutError, URLError) as exc:
        if urlparse(url).hostname != "concellodelugo.gal" or not isinstance(
                getattr(exc, "reason", exc), TimeoutError):
            raise
        return fetch(url)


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
        values = row.xpath(".//time/@datetime")
        links[href] = {"title": clean(titles[0].text_content()), "url": href,
                       "warnings": calendar_warnings(values, dates),
                       "displayed_dates": dates, "calendar_values": values}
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


def sarria_details(days, fetch):
    """Deduplicate by municipal event URL, never by title or date range."""
    events = {}
    pending = []
    for index, day in enumerate(days):
        if index >= 10:
            pending.append({**day, "reason": "Daily page limit"})
            continue
        try:
            page = parse_html(fetch(day["url"]))
            found = {}
            for anchor in page.xpath('descendant-or-self::a[contains(concat(" ",normalize-space(@class)," ")," rs_event_link ")]'):
                path = anchor.get("href", "")
                title = clean(anchor.text_content())
                if title and re.fullmatch(r"/gl/turismo/que-facer/ferias-festas-eventos/evento/\d+-[a-z0-9-]+", path):
                    found[urljoin(day["url"], path)] = title
            if len(found) != day["listed_count"]:
                raise ValueError("Day and event counts differ")
            for url, title in found.items():
                entry = events.setdefault(url, {"url": url, "title": title, "listed_days": []})
                entry["listed_days"].append(day["day"])
                if title != entry["title"]:
                    entry["reason"] = "Titles differ across days"
        except Exception as exc:
            pending.append({**day, "reason": str(exc)[:180]})

    for index, entry in enumerate(events.values()):
        if "reason" in entry:
            continue
        if index >= 10:
            entry["reason"] = "Detail page limit"
            continue
        try:
            doc = parse_html(fetch(entry["url"]))
            scripts = doc.xpath('//script[@type="application/ld+json"]/text()')
            data = [json.loads(raw) for raw in scripts]
            event, = [obj for obj in data if isinstance(obj, dict) and obj.get("@type") == "Event"]
            heading, = doc.xpath("//h1")
            if (event["url"] != entry["url"] or clean(event["name"]) != entry["title"]
                    or clean(heading.text_content()) != entry["title"]
                    or event["eventStatus"].split("/")[-1] != "EventScheduled"):
                raise ValueError("Unconfirmed municipal event identity or status")
            start = datetime.fromisoformat(event["startDate"])
            end = datetime.fromisoformat(event["endDate"])
            if (end < start or not all(start.date().isoformat() <= day <= end.date().isoformat()
                                       for day in entry["listed_days"])):
                raise ValueError("Day outside official event range")
            venue = clean(event["location"]["name"])
            visible, = doc.xpath('//*[@id="rsepro-event-location"]//a')
            if not venue or clean(visible.text_content()) != venue:
                raise ValueError("Venue mismatch")
            entry.update(venue=venue, start=start.isoformat(), end=end.isoformat(),
                         reason="Check actual sessions and admission before publication")
        except Exception as exc:
            entry["reason"] = str(exc)[:180]
    return list(events.values()) + pending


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


def monforte(doc, url, today):
    cells = doc.xpath('//td[@data-date and contains(concat(" ", normalize-space(@class), " "), " single-day ")]')
    if not cells:
        raise ValueError("Monforte month grid missing")
    entries = {}
    for cell in cells:
        classes = cell.get("class").split()
        if "empty" in classes:
            continue
        day = datetime.strptime(cell.get("data-date"), "%Y-%m-%d").date()
        if day < today or "no-entry" in classes:
            continue
        for anchor in cell.xpath(".//a[@href]"):
            href = urljoin(url, anchor.get("href")).split("#")[0]
            title = clean(anchor.text_content())
            if not title or not href.startswith("https://www.monfortedelemos.es/gl/") or href == url:
                continue
            entries[day, href] = {"title": title, "day": day.isoformat(), "url": href}
        if not any(key[0] == day for key in entries):
            raise ValueError("Unrecognized Monforte event cell")
    return list(entries.values())


def viveiro(doc, url, today):
    entries = {}
    for card in cls(doc, "ev"):
        if card.tag != "a":
            continue
        href = urljoin(url, card.get("href", ""))
        if not re.fullmatch(r"https://viveiro[.]gal/eventos/[a-z0-9-]+/?", href):
            continue
        title = clean(" ".join(card.xpath(".//h2//text()")))
        fields = [clean(item.text_content()) for item in card.xpath(".//li")]
        if not title or len(fields) != 2:
            raise ValueError("Unexpected Viveiro event card")
        venue, label = fields
        years = re.findall(r"\b20\d{2}\b", label)
        warnings = []
        if not years:
            warnings.append("Year missing, do not infer current year")
        elif max(map(int, years)) < today.year:
            warnings.append("Past edition")
        entries[href] = {"title": title, "venue": venue, "url": href,
                         "displayed_dates": [label], "warnings": warnings}
    if not entries:
        raise ValueError("Viveiro event cards missing")
    return list(entries.values())


PARSERS = {"www.monfortedelemos.es": monforte, "viveiro.gal": viveiro,
           "turismo.deputacionlugo.gal": provincial, "www.sarria.gal": sarria,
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
            doc = parse_html(fetch_agenda(fetch, url))
            if host in PARSERS:
                entries = PARSERS[host](doc, url, today)
                if host == "www.sarria.gal":
                    record["listed_days"] = len(entries)
                    entries = sarria_details(entries, fetch)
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
    print(json.dumps([{"source": x["source"], "status": x["status"], "links": len(x["links"]), "error": x.get("error"), "flagged": sum(bool(item.get("warnings")) for item in x["links"])} for x in report["sources"]], ensure_ascii=False))
