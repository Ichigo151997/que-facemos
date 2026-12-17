#!/usr/bin/env python3
"""Check availability (not import validity); do not access restricted social networks."""
import argparse
import json
from datetime import datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from import_events import Fetcher, ROOT, write_json
from validate_events import safe_https

SOCIAL = {'instagram.com','facebook.com','tiktok.com','x.com','twitter.com','linkedin.com'}
def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--limit',type=int,default=12); args=parser.parse_args()
    sources=json.loads((ROOT/'sources.json').read_text()); fetch=Fetcher()
    report={'checked_at':datetime.now(ZoneInfo('Europe/Madrid')).isoformat(),'results':[]}
    seen=set(); count=0
    for source in sources['sources']+sources['candidates']:
        url=source.get('rss_url') or source.get('url'); result={'name':source['name'],'url':url}
        host=urlparse(url or '').hostname or ''
        if not url or not safe_https(url) or any(host==s or host.endswith('.'+s) for s in SOCIAL): result['status']='manual_review'
        elif url in seen: continue
        elif count>=args.limit: result['status']='not_checked_this_run'
        else:
            count+=1; seen.add(url)
            try:
                fetch(url); result['status']='reachable_not_import_verified'
            except Exception as exc:
                result['status']='error'; result['error']=str(exc)[:250]
        report['results'].append(result); print(result,flush=True)
    write_json(ROOT/'source-health.json',report)
if __name__=='__main__':main()
