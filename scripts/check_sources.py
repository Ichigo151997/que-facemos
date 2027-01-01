#!/usr/bin/env python3
"""Check every source in rotation; availability does not imply import validation."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from datetime import datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from import_events import Fetcher, ROOT, write_json, parse_html
from validate_events import safe_https

SOCIAL = {'instagram.com','facebook.com','tiktok.com','x.com','twitter.com','linkedin.com'}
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
        url=source.get('website_url') or source.get('rss_url') or source.get('url')
        if isinstance(url,str) and url.startswith('http://'):
            url='https://'+url[7:] # probe secure equivalent only; report exact tested URL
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
    report['unique_urls_checked']=len(found)
    write_json(ROOT/'source-health.json',report)
if __name__=='__main__': main()
