#!/usr/bin/env python3
"""Check every source in rotation; availability does not imply import validation."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from datetime import datetime
from urllib.parse import urlparse, urlsplit, urlunsplit
from zoneinfo import ZoneInfo
from import_events import Fetcher, ROOT, write_json, parse_html
from validate_events import safe_https

SOCIAL = {'instagram.com','facebook.com','tiktok.com','x.com','twitter.com','linkedin.com'}
def canonical_url(value):
    """Deduplicate harmless URL variants while retaining query parameters."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if value.startswith('http://'):
        value = 'https://' + value[7:]
    try:
        parts = urlsplit(value)
        if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password:
            return value or None
        hostname = parts.hostname.lower().rstrip('.')
        port = f':{parts.port}' if parts.port and parts.port != 443 else ''
        path = parts.path.rstrip('/') or '/'
        return urlunsplit(('https', hostname + port, path, parts.query, ''))
    except ValueError:
        return value or None


def summarize_sources(rows, history, urls):
    """Report unique source URLs; availability is not import or publication."""
    configured = set(urls)
    observed = {url: history[url]['status'] for url in configured if url in history}
    return {
        'source_rows': len(rows),
        'unique_urls_configured': len(configured),
        'duplicate_url_rows': sum(row.get('url') in configured for row in rows) - len(configured),
        'manual_review_rows': sum(row.get('status') == 'manual_review' for row in rows),
        'unique_urls_observed': len(observed),
        'unique_urls_reachable': sum(status == 'reachable_not_import_verified' for status in observed.values()),
        'unique_urls_error': sum(status == 'error' for status in observed.values()),
        'unique_urls_not_observed': len(configured) - len(observed),
        'caveat': 'URL reachability is not validated extraction or automatic publication.',
    }


def source_rows():
    config=json.loads((ROOT/'sources.json').read_text())
    directory=json.loads((ROOT/'directory.json').read_text())['sources']
    return [*config['sources'],*config['candidates'],*directory]

def check_group(items):
    # Lugo municipal pages exceeded ten seconds during live checks.
    host=urlparse(items[0]).hostname
    fetch=Fetcher(timeout=22 if host=='concellodelugo.gal' else 10)
    results={}
    for url in items:
        try:
            contents=fetch(url)
            result={'status':'reachable_not_import_verified','bytes':len(contents)}
            # Detect machine-readable feed discovery without asserting dates or parser validity.
            try:
                doc=parse_html(contents)
                result['feed_hints']=doc.xpath('//link[contains(@type,"rss") or contains(@type,"atom")]/@href')[:4]
            except Exception:
                pass
        except Exception as exc:
            result={'status':'error','error':str(exc)[:250]}
        results[url]=result
        print(url,result['status'],flush=True)
    return results

def retain_history(previous, found, checked_at, urls):
    """Keep the last observation for each currently configured URL."""
    history={url:dict(value) for url,value in previous.items() if url in urls}
    for url,result in found.items():
        old=history.get(url,{})
        history[url]={**result,'checked_at':checked_at,
                      'checks':old.get('checks',0)+1,
                      'consecutive_errors':old.get('consecutive_errors',0)+1 if result['status']=='error' else 0}
    return history

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--limit',type=int,default=30,help='Unique URLs per day (0 = all)')
    parser.add_argument('--workers',type=int,default=6)
    args=parser.parse_args()
    now=datetime.now(ZoneInfo('Europe/Madrid'))
    report={'checked_at':now.isoformat(),'results':[]}
    rows=[];urls=[]
    for source in source_rows():
        url=canonical_url(source.get('website_url') or source.get('rss_url') or source.get('url'))
        host=urlparse(url or '').hostname or ''
        result={'name':source['name'],'url':url,'configured_status':source.get('status')}
        if not url or not safe_https(url) or any(host==s or host.endswith('.'+s) for s in SOCIAL):
            result['status']='manual_review'
        elif url not in urls:
            urls.append(url)
        rows.append(result)
    if args.limit>0 and urls:
        # Deterministic daily rotation: later entries and municipal websites get a turn.
        offset=(now.date().toordinal()*args.limit)%len(urls)
        selected=(urls[offset:]+urls[:offset])[:args.limit]
    else:
        selected=urls
    grouped=defaultdict(list)
    for url in selected:
        grouped[urlparse(url).hostname].append(url)
    found={}
    with ThreadPoolExecutor(max_workers=max(1,min(8,args.workers))) as pool:
        for result in pool.map(check_group,grouped.values()):
            found.update(result)
    for row in rows:
        if 'status' not in row:
            row.update(found.get(row['url'],{'status':'not_checked_this_run'}))
    history_path=ROOT/'source-health.json'
    previous=json.loads(history_path.read_text(encoding='utf-8')).get('history',{}) if history_path.exists() else {}
    report['history']=retain_history(previous,found,now.isoformat(),urls)
    report['unique_urls_configured']=len(urls)
    report['unique_urls_ever_checked']=len(report['history'])
    report['results']=rows
    report['summary']=summarize_sources(rows, report['history'], set(urls))
    report['unique_urls_checked']=len(found)
    write_json(ROOT/'source-health.json',report)
if __name__=='__main__': main()
