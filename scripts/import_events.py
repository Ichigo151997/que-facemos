#!/usr/bin/env python3
"""Fetch public official listings; validate before atomically updating the calendar.

No AI-generated events, no social login, no scraping forbidden paths.
Sources with uncertain dates/locality stay in review; failed sources never erase records.
"""
import argparse
import json
import re
import time
import urllib.request
import urllib.robotparser
import urllib.error
import xml.etree.ElementTree as ET
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo
from lxml import html
try:
    from .validate_events import safe_https, event_key, validate, normalized
except ImportError:
    from validate_events import safe_https, event_key, validate, normalized

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT/'events.json'
SOURCES = ROOT/'sources.json'
REVIEW = ROOT/'review.json'
REPORT = ROOT/'import-report.json'
UA = 'QueFacemos/1.0 (public event agenda)'
UNED = 'https://extension.uned.es'
LOCAL = {'Lugo':'Lugo','Aula Foz':'Foz','Aula Viveiro':'Viveiro','Aula Monforte de Lemos':'Monforte de Lemos','Aula Monforte':'Monforte de Lemos','Aula Sarria':'Sarria'}
MONTHS = dict(zip('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),range(1,13)))
GL_MONTHS = dict(zip('xaneiro febreiro marzo abril maio xuño xullo agosto setembro outubro novembro decembro'.split(),range(1,13)))
CULTURA_TERMS='https://www.cultura.gal/es/aviso-legal'
CULTURA_IMAGE_ROOT='/sites/default/files/images/evento/'
def clean(s): return ' '.join(s.split())
def today_madrid(): return datetime.now(ZoneInfo('Europe/Madrid')).date()
def write_json(path, data):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    tmp.replace(path)

class Fetcher:
    def __init__(self): self.robots={}; self.last={}
    def _request(self,url):
        if not safe_https(url): raise ValueError('HTTPS required')
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=25) as r:
            if not safe_https(r.geturl()): raise ValueError('non-HTTPS redirect')
            data=r.read(8_000_001)
            if len(data)>8_000_000: raise ValueError('response too large')
            return data
    def __call__(self,url):
        p=urlparse(url); origin=f'{p.scheme}://{p.netloc}'
        if origin not in self.robots:
            rp=urllib.robotparser.RobotFileParser()
            try: rp.parse(self._request(origin+'/robots.txt').decode('utf-8','replace').splitlines())
            except urllib.error.HTTPError as e:
                if e.code not in (404,410): raise
                rp.parse([])
            self.robots[origin]=rp
        rp=self.robots[origin]
        if not rp.can_fetch(UA,url): raise ValueError('robots.txt disallows URL')
        delay=max(1.0,rp.crawl_delay(UA) or 0)
        if origin in self.last: time.sleep(max(0,delay-(time.monotonic()-self.last[origin])))
        try: return self._request(url)
        finally: self.last[origin]=time.monotonic()

def cls(root,name):
    return root.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), $needle)]',needle=' '+name+' ')

def parse_html(data):
    return html.fromstring(data.decode('utf-8','replace') if isinstance(data,bytes) else data)

def class_text(root,name):
    nodes=cls(root,name)
    return clean(nodes[0].text_content()) if nodes else ''

def parse_uned_date(s):
    s=clean(s.casefold())
    months='|'.join(MONTHS)
    m=re.fullmatch(r'(?:del )?(\d{1,2})(?: de ('+months+r'))?(?: de (\d{4}))? al (\d{1,2}) de ('+months+r') de (\d{4})',s)
    if m:
        d1,m1,y1,d2,m2,y2=m.groups()
        end=date(int(y2),MONTHS[m2],int(d2)); year=int(y1 or y2)
        if not y1 and m1 and MONTHS[m1]>end.month: year-=1
        start=date(year,MONTHS[m1 or m2],int(d1))
        if end<start: raise ValueError('reversed dates')
        return start,end
    m=re.fullmatch(r'(\d{1,2}) de ('+months+r') de (\d{4})',s)
    if m:
        day,month,year=m.groups(); start=date(int(year),MONTHS[month],int(day)); return start,start
    raise ValueError('unrecognized UNED date: '+s)

def base(title,town,venue,start,link,category,audience,modality,today,**kwargs):
    return dict(title={'gl':title,'es':title},town=town,venue=venue,date=start.isoformat(),source_url=link,category=category,audience=audience,modality=modality,price=None,verified=True,verified_on=today.isoformat(),**kwargs)

def cultura_image_url(candidate,source_url):
    """Only specific event images on the official reusable-content portal."""
    if not isinstance(candidate,str) or not candidate.strip(): return None
    image=urljoin(source_url,candidate)
    if not safe_https(image): return None
    p=urlparse(image)
    if p.hostname!='www.cultura.gal' or not p.path.startswith(CULTURA_IMAGE_ROOT): return None
    if not re.search(r'\.(jpg|jpeg|png|webp)$',p.path,re.I): return None
    if re.search(r'(^|[/_-])(logo|default|placeholder|sin_imagen|sen_imaxe)([/_.-]|$)',p.path.rsplit('/',1)[-1],re.I): return None
    return image

def attach_cultura_image(event,candidates):
    if event.get('image_path') or event.get('image_url'): return event
    for candidate in candidates:
        image=cultura_image_url(candidate,event['source_url'])
        if image:
            event.update(image_url=image,original_image_url=image,image_credit='Cultura de Galicia · Xunta de Galicia',image_permission_url=CULTURA_TERMS)
            break
    return event

def enrich_cultura_image(event,data):
    """Use event-specific metadata on the matching detail page."""
    doc=parse_html(data)
    titles=[clean(x.text_content()) for x in doc.xpath('//h1')]
    expected=normalized(event['title']['es'])
    if not any(normalized(t).removeprefix('evento: ')==expected for t in titles): return event
    return attach_cultura_image(event,doc.xpath('//meta[@property="og:image"]/@content | //*[@itemprop="image"]/@src | //*[@itemprop="image"]/@content'))

def parse_cultura(data,today):
    """RSS info has explicit date/hour + 'venue - municipality - province'.
    pubDate must agree with the visible event day (it is not trusted on its own).
    """
    root=ET.fromstring(data)
    if root.tag!='rss' or root.find('channel') is None: raise ValueError('not the expected RSS')
    events=[]; review=[]
    for item in root.findall('./channel/item'):
        title=clean(item.findtext('title') or ''); link=(item.findtext('link') or '').strip()
        try:
            description_doc=html.fromstring(item.findtext('description') or '<div/>')
            info=description_doc.xpath('//div[@class="info"]')
            if not info: continue
            br=info[0].xpath('./br')
            if not br: continue
            location=clean(br[0].tail or '')
            parts=location.rsplit(' - ',2)
            if len(parts)!=3 or parts[-1]!='Lugo': continue
            venue,town,_=parts
            shown=clean(info[0].text or '')
            m=re.fullmatch(r'(\d{1,2}) de ([a-záéíóúñ]+)(?:, (\d{1,2}:\d{2}))?',shown)
            pub=parsedate_to_datetime(item.findtext('pubDate')).astimezone(ZoneInfo('Europe/Madrid'))
            if not m or GL_MONTHS.get(m[2])!=pub.month or int(m[1])!=pub.day: raise ValueError('ambiguous date')
            if pub.date()<today: continue
            if not safe_https(link) or urlparse(link).hostname!='www.cultura.gal' or not title or not town or not venue: raise ValueError('missing source fields')
            x=base(title,town,venue,pub.date(),link,'Talleres' if 'obradoiro' in normalized(title) else 'Cultura','all','presencial',today,organizer='Cultura de Galicia',source_id='cultura:'+link.rsplit('/',1)[-1])
            if m[3]:
                h=''.join(m[3].split()).zfill(5)
                if h!=pub.strftime('%H:%M'): raise ValueError('date/time disagreement')
                x['time']=h
            attach_cultura_image(x,description_doc.xpath('//img/@src')+[el.get('url') for el in item.findall('enclosure') if (el.get('type') or '').startswith('image/')])
            events.append(x)
        except (ValueError,TypeError,IndexError) as e:
            review.append({'title':title,'url':link,'status':'pending_review','reason':str(e)})
    return events,review

def parse_uned_listing(data,today):
    doc=parse_html(data)
    cards=cls(doc,'contenidoActividad')
    if not cards:
        # Distinguish an empty result from a changed/broken page.
        if not cls(doc,'indiceHtml'): raise ValueError('UNED listing structure not found')
        return [],[]
    items=[]; review=[]
    for card in cards:
        title=class_text(card,'tituloActividad'); center=class_text(card,'etiquetaCentroActividad'); modality=class_text(card,'modalidadActividad')
        typ=class_text(card,'nombreTipologia')
        urls=card.xpath('.//a[contains(@href,"/actividad/idactividad/")]/@href')
        link=urljoin(UNED,urls[0]) if urls else ''
        try:
            if typ not in ('Extensión Universitaria','Cursos de centros'): continue
            # Actividades UNED fóra dos centros locais: só con acceso online confirmado.
            if center not in LOCAL and modality not in ('Online','Online o presencial'): continue
            if not title or not center or not re.fullmatch(r'https://extension\.uned\.es/actividad/idactividad/\d+',link): raise ValueError('missing title/center/detail URL')
            if modality not in ('Online','Online o presencial','Presencial','Semipresencial'): raise ValueError('unknown modality')
            start,end=parse_uned_date(class_text(card,'fechaActividad'))
            if start<today: continue  # do not announce already-started courses as new
            local=center in LOCAL
            mode='online' if modality=='Online' or not local else 'mixta' if modality in ('Online o presencial','Semipresencial') else 'presencial'
            town=LOCAL[center] if local else 'Online'
            venue='UNED '+center.removeprefix('Aula ') if local else 'UNED '+center
            e=base(title,town,venue,start,link,'Cursos','kids' if re.search(r'\b(niños|niñas)\b',title,re.I) else 'adult',mode,today,organizer=venue,source_id='uned:'+link.rsplit('/',1)[-1])
            if end>start: e.update(end_date=end.isoformat(),date_type='range')
            items.append(e)
        except ValueError as ex: review.append({'title':title,'url':link,'status':'pending_review','reason':str(ex)})
    return items,review

SPANISH_WEEKDAYS=['lunes','martes','miércoles','jueves','viernes','sábado','domingo']

def parse_uned_program(doc,start,end):
    """Verified program rows; dates must be inside the published event period."""
    sessions=[]
    for row in doc.xpath('//ul[@id="programa"]/li'):
        labels=row.xpath('./span[contains(concat(" ",normalize-space(@class)," ")," fechas_programa ")]')
        if len(labels)!=1: return []
        label=clean(labels[0].text_content()).casefold()
        match=re.fullmatch(r'(?:(lunes|martes|miércoles|jueves|viernes|sábado|domingo),? )?(\d{1,2}) de ([a-záéíóú]+)(?: de (\d{4}))?',label)
        if not match or match[3] not in MONTHS: return []
        candidates=[]
        for year in range(start.year,end.year+1):
            try: day=date(year,MONTHS[match[3]],int(match[2]))
            except ValueError: continue
            if start<=day<=end and (not match[4] or year==int(match[4])) and (not match[1] or SPANISH_WEEKDAYS[day.weekday()]==match[1]): candidates.append(day)
        if len(candidates)!=1: return []
        day=candidates[0].isoformat()
        slots=row.xpath('.//span[contains(concat(" ",normalize-space(@class)," ")," h ")]')
        found=[]
        for slot in slots:
            times=re.fullmatch(r'(\d{1,2}:\d{2})\s*[-–]\s*(\d{1,2}:\d{2})(?:\s*h\.?)?',clean(slot.text_content()))
            if times:
                a,b=(v.zfill(5) for v in times.groups())
                if all(re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',v) for v in (a,b)) and a<=b: found.append({'date':day,'time':a,'end_time':b})
        sessions.extend(found or [{'date':day}])
    unique={(v['date'],v.get('time',''),v.get('end_time','')):v for v in sessions}
    return [unique[key] for key in sorted(unique)] if len({v['date'] for v in sessions})>=2 else []

def enrich_uned(e,data):
    doc=parse_html(data)
    title=doc.xpath('//h2[@itemprop="name"]')
    if not title or normalized(clean(title[0].text_content()))!=normalized(e['title']['es']): raise ValueError('detail title disagrees')
    dt=doc.xpath('//dt[normalize-space(.)="Lugar y fechas"]/following-sibling::dd[1]')
    if not dt: raise ValueError('missing detail date')
    date_line=clean(dt[0].text or '')
    start,end=parse_uned_date(date_line)
    if start.isoformat()!=e['date'] or end.isoformat()!=e.get('end_date',e['date']): raise ValueError('detail date disagrees')
    if end>start:
        sessions=parse_uned_program(doc,start,end)
        if sessions: e['sessions']=sessions
    modality=doc.xpath('//*[@itemprop="description" and starts-with(@content,"Actividad ")]/@content')
    if not modality: raise ValueError('missing detail modality')
    m=normalized(modality[0])
    if e['modality']=='online' and not ('online' in m or 'linea' in m): raise ValueError('online modality disagrees')
    if e['modality']!='online' and 'presencial' not in m: raise ValueError('in-person modality disagrees')
    for line in dt[0].xpath('./br/following-sibling::text()'):
        times=re.search(r'(?:De )?(\d{1,2}:\d{2}) a (\d{1,2}:\d{2})',clean(line),re.I)
        if times: e.update(time=times[1].zfill(5),end_time=times[2].zfill(5));break
    for table in cls(doc,'tabla_precios'):
        headers=table.xpath('./thead/tr/th')
        for pos,th in enumerate(headers):
            if th.get('idtipousuario')=='1':
                cells=table.xpath('./tbody/tr[1]/td')
                if 0<=pos-1<len(cells):
                    val=cells[pos-1].get('content')
                    if val is not None:
                        try: e['price']=float(val.replace(',','.'))
                        except ValueError: pass
    links=doc.xpath('//a[contains(@href,"/inscripcion/idactividad/")]/@href')
    for link in links:
        if link==UNED+'/inscripcion/idactividad/'+e['source_id'].split(':')[1]: e['registration_url']=link;break
    if not e.get('registration_url'):
        raise ValueError('public registration link not found; access not confirmed')
    return e

def merge(existing,incoming):
    # Prefer individually verified manual records; update automatically managed sources.
    out=list(existing); ids={e.get('source_id'):i for i,e in enumerate(out) if e.get('source_id')}
    keys={event_key(e):i for i,e in enumerate(out)}
    urlkeys={(e.get('source_url'),e.get('date')):i for i,e in enumerate(out) if 'extension.uned.es/actividad/' in e.get('source_url','') or 'cultura.gal/gl/evento/' in e.get('source_url','')}
    added=updated=0
    for e in incoming:
        idx=ids.get(e['source_id']) if e.get('source_id') else None
        if idx is None: idx=urlkeys.get((e.get('source_url'),e.get('date')))
        if idx is None: idx=keys.get(event_key(e))
        if idx is None:
            out.append(e); idx=len(out)-1; added+=1
        elif out[idx].get('source_id') and out[idx].get('source_id')==e.get('source_id'):
            # Preserve optional data if the public detail did not include it today.
            old=out[idx]; new={**old,**{k:v for k,v in e.items() if v is not None}}
            if (new.get('date'),new.get('end_date'))!=(old.get('date'),old.get('end_date')):
                for field in ('sessions','schedule_note'):
                    if field not in e: new.pop(field,None)
            if e.get('sessions') and 'schedule_note' not in e: new.pop('schedule_note',None)
            # Keep curated photos and credit/permission together on subsequent imports.
            if old.get('image_path') or old.get('image_url'):
                for field in ('image_path','image_url','image_credit','image_permission_url','image_alt','original_image_url'):
                    if field in old: new[field]=old[field]
                    else: new.pop(field,None)
            elif old.get('original_image_url') and 'original_image_url' not in e:
                new['original_image_url']=old['original_image_url']
            if isinstance(old.get('title'),dict) and old['title'].get('gl')!=old['title'].get('es'): new['title']=old['title']
            if {k:v for k,v in new.items() if k!='verified_on'}!={k:v for k,v in old.items() if k!='verified_on'}:
                out[idx]=new; updated+=1
        if not out[idx].get('sessions') and e.get('sessions') and (out[idx].get('date'),out[idx].get('end_date'))==(e.get('date'),e.get('end_date')):
            candidate={**out[idx],'sessions':e['sessions']}
            candidate.pop('schedule_note',None)
            if not validate([candidate]):
                out[idx]=candidate; updated+=1
        if not (out[idx].get('image_path') or out[idx].get('image_url')) and e.get('image_url'):
            fields=('image_url','image_credit','image_permission_url','image_alt','original_image_url')
            candidate={**out[idx],**{k:e[k] for k in fields if k in e}}
            if not validate([candidate]):
                out[idx]=candidate; updated+=1
        if e.get('source_id'):
            if not out[idx].get('source_id'):
                out[idx]={**out[idx],'source_id':e['source_id']}; updated+=1
            ids[e['source_id']]=idx
        keys[event_key(e)]=idx
    return sorted(out,key=lambda e:(e['date'],e.get('time') or '',e['title'].get('es','') if isinstance(e['title'],dict) else e['title'])),added,updated

def import_events(dry_run=False,center_limit=8,fetch=None,today=None,sources=None,report_path=None):
    today=today or today_madrid(); fetch=fetch or Fetcher()
    config=sources or json.loads(SOURCES.read_text(encoding='utf-8'))
    existing=json.loads(EVENTS.read_text(encoding='utf-8'))
    if not isinstance(existing,list): raise ValueError('events must be an array')
    report={'date':today.isoformat(),'results':[]}; incoming=[]; queue=[]
    for source in config.get('sources',[]):
        if source.get('status')!='validated': continue
        info={'name':source['name'],'url':source['url'],'status':'error','verified':0,'review':0}
        try:
            if source['type']=='cultura_rss':
                events,review=parse_cultura(fetch(source['url']),today)
                for event in events[:12]:
                    if not event.get('image_url'):
                        try: enrich_cultura_image(event,fetch(event['source_url']))
                        except Exception: pass  # lack of a photo must not unpublish a verified event
            elif source['type']=='uned_index':
                roots=[source['url'],UNED+'/indice/idcentro/41']
                first=fetch(roots[0]); doc=parse_html(first)
                ids=[o.get('value') for o in doc.xpath('(//select)[1]/option') if (o.get('value') or '').isdigit() and o.get('value')!='41']
                if ids and center_limit:
                    # Rotate through all centers without hammering the server.
                    offset=(today.toordinal()*center_limit)%len(ids)
                    roots.extend(UNED+'/indice/idcentro/'+ids[(offset+i)%len(ids)] for i in range(min(center_limit,len(ids))))
                events=[];review=[]; seen=set()
                for url in roots:
                    try:
                        found,pending=parse_uned_listing(first if url==roots[0] else fetch(url),today); review.extend(pending)
                        for event in found:
                            if event['source_id'] not in seen:
                                seen.add(event['source_id']); events.append(event)
                    except Exception as ex: review.append({'url':url,'status':'pending_review','reason':str(ex)[:250]})
                # Cross-check local and a bounded number of national detail pages.
                verified=[]
                for event in sorted(events,key=lambda e:(e['town']=='Online',e['date']))[:35]:
                    try: verified.append(enrich_uned(event,fetch(event['source_url'])))
                    except Exception as ex: review.append({'title':event['title']['es'],'url':event['source_url'],'status':'pending_review','reason':str(ex)[:250]})
                if len(events)>35: review.append({'url':source['url'],'status':'pending_review','reason':f'{len(events)-35} listings deferred by detail request limit'})
                events=verified
            else: raise ValueError('unsupported adapter')
            for e in events:
                if validate([e]): review.append({'title':e['title']['es'],'url':e['source_url'],'status':'pending_review','reason':'; '.join(validate([e]))})
                else: incoming.append(e); info['verified']+=1
            queue.extend(review); info['review']=len(review);info['status']='partial' if review else 'ok'
            info['review_examples']=review[:5]
        except Exception as ex: info['error']=str(ex)[:250]
        report['results'].append(info);print(json.dumps(info,ensure_ascii=False))
    result,added,updated=merge(existing,incoming)
    errors=validate(result)
    report.update(added=added,updated=updated,total=len(result),validation_errors=errors)
    if not dry_run:
        write_json(REPORT,report)
        old_review=json.loads(REVIEW.read_text(encoding='utf-8')) if REVIEW.exists() else []
        # Preserve manual candidates; replace repeated automatic issues by URL + reason.
        unique={(x.get('url'),x.get('reason'),x.get('title')):x for x in old_review+queue}
        write_json(REVIEW,list(unique.values()))
        if not errors and (added or updated): write_json(EVENTS,result)
    if report_path: write_json(Path(report_path),report)
    print(json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=False))
    if errors: raise ValueError('validation failed; public calendar unchanged')
    if report['results'] and all(i['status']=='error' for i in report['results']): raise RuntimeError('All source imports failed; public calendar unchanged')
    return report,result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--center-limit',type=int,default=8)
    p.add_argument('--report',type=Path,help='write report even for dry-run')
    args=p.parse_args()
    import_events(args.dry_run,max(0,args.center_limit),report_path=args.report)

