#!/usr/bin/env python3
"""Discovery only; candidates from public listing links require human review."""
import json
from urllib.parse import urljoin,urlparse
from scripts.import_events import Fetcher, parse_html, write_json, ROOT
from scripts.validate_events import safe_https
from datetime import datetime
from zoneinfo import ZoneInfo
FEEDS=[
 ('Xuventude Lugo','https://concellodelugo.gal/gl/general-temas/xuventude','/gl/novas/'),
 ('Lug Open Factory ERTL','https://www.lugopenfactory.com/es/school/','/es/portfolios/'),
 ('Turismo Lugo Nadal','https://mapas.lugo.gal/es/navidad-2026','/resource/'),
 ('Concello de Monforte','https://www.monfortedelemos.es/es/cultura/actualidad','/noticias/'),
 ('Sala Tebras','https://salatebras.com/agenda/','/eventos/'),
 ('VivaLugo — artes escénicas e música','https://vivalugo.es/agenda/','/evento/')
]
def discover():
 fetch=Fetcher(); review=json.loads((ROOT/'review.json').read_text()); seen={x.get('url') for x in review}
 seen.update(e.get('source_url') for e in json.loads((ROOT/'events.json').read_text()))
 logs=[]
 for name,url,pattern in FEEDS:
  count=0
  try:
   doc=parse_html(fetch(url))
   for a in doc.xpath('//a[@href]'):
    link=urljoin(url,a.get('href')); title=' '.join(a.text_content().split())
    if not safe_https(link) or urlparse(link).hostname!=urlparse(url).hostname or pattern not in link or not title or link in seen: continue
    review.append({'title':title[:200],'url':link,'source':name,'status':'pending_review','reason':'Listing only: check full event date, timing, access, location and price.'})
    seen.add(link);count+=1
    if count>=25:break
   logs.append({'name':name,'status':'ok','new_candidates':count})
  except Exception as e: logs.append({'name':name,'status':'error','error':str(e)[:250]})
  print(logs[-1],flush=True)
 write_json(ROOT/'review.json',review)
 write_json(ROOT/'discovery-report.json',{'checked_at':datetime.now(ZoneInfo('Europe/Madrid')).isoformat(),'results':logs})
if __name__=='__main__':discover()
