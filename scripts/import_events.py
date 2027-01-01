#!/usr/bin/env python3
"""Fetch public official listings; validate before atomically updating the calendar.

No AI-generated events, no social login, no scraping forbidden paths.
Sources with uncertain dates/locality stay in review; failed sources never erase records.
"""
import argparse
import hashlib
import json
import re
from difflib import SequenceMatcher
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
    def __init__(self,timeout=25): self.robots={}; self.last={}; self.timeout=timeout
    def _request(self,url):
        if not safe_https(url): raise ValueError('HTTPS required')
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=self.timeout) as r:
            if not safe_https(r.geturl()): raise ValueError('non-HTTPS redirect')
            data=r.read(8_000_001)
            if len(data)>8_000_000: raise ValueError('response too large')
            return data
    def __call__(self,url):
        if not safe_https(url): raise ValueError('HTTPS required')
        p=urlparse(url)
        if not p.hostname.isascii():
            host=p.hostname.encode('idna').decode('ascii')
            p=p._replace(netloc=host if p.port is None else f'{host}:{p.port}')
            url=p.geturl()
        origin=f'{p.scheme}://{p.netloc}'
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
            if len(parts)!=3 or parts[-1] not in {'Lugo','A Coruña','Ourense','Pontevedra'}: continue
            venue,town,province=parts
            if province!='Lugo' and not re.search(r'festival|xira|gira|musical|sinfoni|orquestra|orquesta|monologo', normalized(title)): continue
            shown=clean(info[0].text or '')
            m=re.fullmatch(r'(\d{1,2}) de ([a-záéíóúñ]+)(?:, (\d{1,2}:\d{2}))?',shown)
            pub=parsedate_to_datetime(item.findtext('pubDate')).astimezone(ZoneInfo('Europe/Madrid'))
            if not m or GL_MONTHS.get(m[2])!=pub.month or int(m[1])!=pub.day: raise ValueError('ambiguous date')
            if pub.date()<today: continue
            if not safe_https(link) or urlparse(link).hostname!='www.cultura.gal' or not title or not town or not venue: raise ValueError('missing source fields')
            if province!='Lugo':
                review.append({'title':title,'url':link,'status':'pending_review','reason':'Potential Galician major event: verify national reach and organizer','town':town,'province':province,'date':pub.date().isoformat()})
                continue
            x=base(title,town,venue,pub.date(),link,'Talleres' if 'obradoiro' in normalized(title) else 'Cultura','unknown','presencial',today,source_id='cultura:'+link.rsplit('/',1)[-1])
            if m[3]:
                h=''.join(m[3].split()).zfill(5)
                if h!=pub.strftime('%H:%M'): raise ValueError('date/time disagreement')
                x['time']=h
            attach_cultura_image(x,description_doc.xpath('//img/@src')+[el.get('url') for el in item.findall('enclosure') if (el.get('type') or '').startswith('image/')])
            events.append(x)
        except (ValueError,TypeError,IndexError) as e:
            review.append({'title':title,'url':link,'status':'pending_review','reason':str(e)})
    return events,review

CORUNA='https://www.coruna.gal'
def parse_coruna_major(data,today):
    # The municipal concert listing has schema.org dates, venue and municipality.
    # Only large-venue concerts with explicit tour or major-concert signals qualify.
    doc=parse_html(data)
    cards=doc.xpath('//li[contains(concat(" ",normalize-space(@class)," ")," listadoEvento ")]')
    if not cards: raise ValueError('municipal concert listing format not recognized')
    events=[];review=[]
    for card in cards:
        names=card.xpath('.//h1[@property="name"]/a')
        if not names: continue
        name=clean(names[0].text_content()); url=urljoin(CORUNA,names[0].get('href',''))
        uid=re.search(r'/suceso/(\d+)$',urlparse(url).path)
        towns=card.xpath('.//*[@property="addressLocality"]/text()')
        venues=card.xpath('.//*[@property="location"]//*[@property="name"]/text()')
        starts=card.xpath('.//*[@property="startDate"]/@content')
        ends=card.xpath('.//*[@property="endDate"]/@content')
        if not uid or urlparse(url).hostname!='www.coruna.gal' or not towns or not venues or not starts: continue
        if normalized(towns[0])!='a coruna' or normalized(venues[0])!='coliseum': continue
        title=normalized(name)
        if re.search(r'aplaz|cancel|suspend|adiad', title):
            review.append({'title':name,'url':url,'status':'pending_review','reason':'Cancellation or postponement notice; verify replacement date'})
            continue
        try:
            day=date.fromisoformat(starts[0][:10])
            if day<today: continue
            if ends and ends[0][:10]!=starts[0][:10]:
                raise ValueError('multiple days; confirm individual sessions')
            if not re.search(r'\b(concerto|concierto|tour|gira|xira|mythos|kase)\b',title):
                review.append({'title':name,'url':url,'status':'pending_review','reason':'Coliseum concert; verify national scope'})
                continue
            event=base(name,'A Coruña','Coliseum',day,url,'Concertos','unknown','presencial',today,source_id='coruna:'+uid[1],province='A Coruña',scope='galicia_major')
            hours=card.xpath('.//section[contains(@class,"horario")]//*[@property="duration"]/p[1]//text()')
            match=re.search(r'(?<!\d)([01]?\d|2[0-3])[.:]([0-5]\d)\s*h',clean(' '.join(hours)))
            if match: event['time']=f'{int(match[1]):02}:{match[2]}'
            events.append(event)
        except ValueError as ex: review.append({'title':name,'url':url,'status':'pending_review','reason':str(ex)})
    return events,review

def verify_coruna_major(event,data):
    doc=parse_html(data)
    dates=doc.xpath('//*[@property="startDate"]/@content')
    venue=doc.xpath('//*[@property="location"]//*[@property="name"]/text()')
    town=doc.xpath('//*[@property="addressLocality"]/text()')
    titles=doc.xpath('//h1[@property="name"]')
    if not dates or dates[0][:10]!=event['date'] or not venue or normalized(venue[0])!='coliseum' or not town or normalized(town[0])!='a coruna' or not titles:
        raise ValueError('detail date/location/title disagrees with listing')
    name=clean(titles[0].text_content()); title=normalized(name)
    if re.search(r'aplaz|cancel|suspend|adiad',title): raise ValueError('event postponed or cancelled')
    # Require detail start time to agree if it is provided on the listing.
    hours=doc.xpath('//*[@property="duration"]/p[1]//text()')
    match=re.search(r'(?<!\d)([01]?\d|2[0-3])[.:]([0-5]\d)\s*h',clean(' '.join(hours)))
    if match:
        hour=f'{int(match[1]):02}:{match[2]}'
        if event.get('time') and event['time']!=hour: raise ValueError('detail time differs')
        event['time']=hour
    elif event.get('time'): raise ValueError('detail time missing')
    return event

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

def title_variants(e):
    title=e.get('title','')
    values=title.values() if isinstance(title,dict) else [title]
    stop={'concerto','concierto','obradoiro','taller','exposicion','mostra','curso','de','do','da','del','la','el','e','y','en'}
    return {tuple(word for word in re.findall(r'\w+',normalized(v)) if word not in stop) for v in values if isinstance(v,str) and v}

def duplicate_match(existing,incoming):
    candidates=[]
    for index,old in enumerate(existing):
        if normalized(old.get('town',''))!=normalized(incoming.get('town','')) or old.get('date')!=incoming.get('date'):
            continue
        if old.get('time') and incoming.get('time') and old['time']!=incoming['time']: continue
        if old.get('venue') and incoming.get('venue') and normalized(old['venue'])!=normalized(incoming['venue']): continue
        a,b=title_variants(old),title_variants(incoming)
        if any(x and x==y for x in a for y in b):
            candidates.append((index,True))
        elif any(len(x)>=2 and len(y)>=2 and SequenceMatcher(None,' '.join(x),' '.join(y)).ratio()>=.88 for x in a for y in b):
            candidates.append((index,False))
    if len(candidates)==1 and candidates[0][1]: return candidates[0][0],False
    return None,bool(candidates)

def merge(existing,incoming,review=None,metrics=None):
    # Prefer individually verified manual records; update automatically managed sources.
    out=list(existing); ids={e.get('source_id'):i for i,e in enumerate(out) if e.get('source_id')}
    for i,e in enumerate(out):
        for alias in e.get('source_aliases',[]): ids[alias]=i
    keys={event_key(e):i for i,e in enumerate(out)}
    urlkeys={(e.get('source_url'),e.get('date')):i for i,e in enumerate(out) if 'extension.uned.es/actividad/' in e.get('source_url','') or 'cultura.gal/gl/evento/' in e.get('source_url','')}
    added=updated=0
    for e in incoming:
        idx=ids.get(e['source_id']) if e.get('source_id') else None
        if idx is None: idx=urlkeys.get((e.get('source_url'),e.get('date')))
        if idx is None: idx=keys.get(event_key(e))
        ambiguous=False
        if idx is None: idx,ambiguous=duplicate_match(out,e)
        if ambiguous and review is not None:
            review.append({'title':e['title'].get('es') or e['title'].get('gl') if isinstance(e['title'],dict) else e['title'],'url':e['source_url'],'status':'pending_review','reason':'Possible duplicate; manual confirmation required','date':e['date']})
            if metrics is not None: metrics['possible_duplicates']+=1
            continue
        if idx is not None:
            if metrics is not None: metrics['matched_existing']+=1
            if out[idx].get('source_url')!=e.get('source_url'):
                old=out[idx]; urls=list(dict.fromkeys([*old.get('additional_sources',[]),e['source_url']]))
                combined={**old,'additional_sources':urls}
                if (e.get('source_id','').startswith('library:') and
                        old.get('source_id','').startswith('cultura:') and
                        event_key(e)==event_key(old) and e['venue']==old['venue']):
                    # Preserve Cultura's ID and photo while adding official admission details.
                    for field in ('registration_required','summary','price','audience'):
                        combined[field]=e[field]
                if combined!=old:
                    out[idx]=combined;updated+=1
        if idx is None:
            e=dict(e)
            if not e.get('id'):
                stable=[e['source_url'],e['date'],e.get('time',''),e['title'].get('es','') if isinstance(e['title'],dict) else e['title']]
                e['id']='qf-'+hashlib.sha256(json.dumps(stable,ensure_ascii=False).encode()).hexdigest()[:24]
            out.append(e); idx=len(out)-1; added+=1
        elif out[idx].get('source_id') and out[idx].get('source_id')==e.get('source_id'):
            # Preserve optional data if the public detail did not include it today.
            old=out[idx]; new={**old,**{k:v for k,v in e.items() if v is not None}}
            if e.get('audience')=='unknown' and old.get('audience') not in (None,'unknown'): new['audience']=old['audience']
            if e['source_id'].startswith('library:') and 'end_time' not in e:
                new.pop('end_time',None)
            if old.get('id'): new['id']=old['id']
            if old.get('scope')=='galicia_major':
                new['source_url']=old['source_url']
                if old.get('summary'): new['title']=old['title']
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

def discover_press(source, fetch, today, existing):
    """Public listing discovery only; newspaper headlines are not verified events."""
    keywords = re.compile(r'conciert|concert|festival|taller|obradoir|curso|feria|feira|mercad|exposici|teatro|espect[aá]cul|charla|conferencia|deport|fiesta|festa|contacont|actividade|actividad|cancel|suspend|aplaz|adiad', re.I)
    links = {}
    errors = []
    for url in source.get('listing_urls', [source['url']]):
        try:
            doc = parse_html(fetch(url))
            for a in doc.xpath('//a[@href]'):
                href = urljoin(url, a.get('href')).split('#')[0].split('?')[0]
                p = urlparse(href)
                if p.scheme != 'https' or p.hostname != urlparse(source['url']).hostname:
                    continue
                if not re.search(r'\\.html?$|/noticia/|/articulo/', p.path, re.I):
                    continue
                title = clean(a.text_content())
                if len(title) < 12:
                    continue
                links[href] = title
        except Exception as exc:
            errors.append({'url': url, 'error': str(exc)[:250]})
    known = {u for e in existing for u in [e.get('source_url'), *e.get('additional_sources', [])] if u}
    candidates = [(u,t) for u,t in links.items() if keywords.search(t)]
    pending = []
    duplicates = 0
    for url,title in candidates:
        change = bool(re.search(r'cancel|suspend|aplaz|adiad', title, re.I))
        if url in known and not change:
            duplicates += 1
            continue
        pending.append({'title': title, 'url': url, 'status': 'pending_review',
                        'reason': 'Press discovery: verify future event date, municipality, venue and organizer before publication' if not change else 'Press discovery: possible cancellation or change; verify with organizer'})
    stats = {'articles_analyzed': len(links), 'activities_detected': len(candidates),
             'new_published': 0, 'duplicates_avoided': duplicates,
             'pending_review': len(pending), 'access_errors': errors}
    return pending, stats

def discover_library(source, fetch, today):
    """Discover official detail URLs without assuming listing dates are correct."""
    root=source['url'].rstrip('/')
    doc=parse_html(fetch(root))
    pending={}
    for a in doc.xpath('//a[@href]'):
        url=urljoin(root+'/',a.get('href')).split('#')[0].split('?')[0]
        if not url.startswith(root+'/') or not re.fullmatch(r'[a-z0-9][a-z0-9-]*',url[len(root)+1:]):
            continue
        title=clean(a.text_content())
        if title:
            pending[url]={'title':title,'url':url,'status':'pending_review',
                          'reason':'Official library detail: verify date, time and registration before publication'}
    if not pending:
        raise ValueError('No official library detail links extracted')
    return list(pending.values())

def library_ics_times(data, metadata=None):
    """Accept one explicit, timed VEVENT; reject ambiguous or cancelled records."""
    raw=data.decode('utf-8-sig') if isinstance(data,bytes) else data
    raw=re.sub(r'\r?\n[ \t]','',raw)
    blocks=re.findall(r'BEGIN:VEVENT\r?\n(.*?)\r?\nEND:VEVENT',raw,re.S)
    if len(blocks)!=1: raise ValueError('expected one calendar event')
    fields={}
    for line in blocks[0].splitlines():
        key,sep,value=line.partition(':')
        if sep: fields.setdefault(key.split(';')[0],[]).append((key,value))
    if any(v.upper()=='CANCELLED' for _,v in fields.get('STATUS',[])) or 'RRULE' in fields:
        raise ValueError('cancelled or recurring calendar event requires review')
    if any(key in fields for key in ('RDATE','EXDATE','RECURRENCE-ID')):
        raise ValueError('unsupported calendar recurrence')
    if metadata is not None:
        for key in ('SUMMARY','LOCATION'):
            values=fields.get(key,[])
            if len(values)==1:
                metadata['calendar_'+key.lower()]=clean(values[0][1].replace(r'\,',','))
    def stamp(name):
        values=fields.get(name,[])
        if len(values)!=1: raise ValueError('missing or ambiguous '+name)
        key,value=values[0]
        if not re.fullmatch(r'\d{8}T\d{6}Z?',value): raise ValueError('explicit time required')
        dt=datetime.strptime(value.rstrip('Z'),'%Y%m%dT%H%M%S')
        if value.endswith('Z'):
            return dt.replace(tzinfo=ZoneInfo('UTC')).astimezone(ZoneInfo('Europe/Madrid'))
        if 'TZID=Europe/Madrid' not in key.split(';'): raise ValueError('unknown calendar timezone')
        return dt.replace(tzinfo=ZoneInfo('Europe/Madrid'))
    start=stamp('DTSTART'); end=stamp('DTEND')
    if end<start: raise ValueError('invalid calendar duration')
    # Xunta repeats DTSTART when no duration is supplied.
    return start,end if end>start else None

def enrich_library_candidate(candidate,fetch):
    url=candidate['url']; doc=parse_html(fetch(url))
    result=dict(candidate)
    articles=doc.xpath('//article[contains(concat(" ",normalize-space(@class)," ")," node--view-mode-full ")]')
    if len(articles)==1:
        headings=doc.xpath('//h1')
        if len(headings)==1:
            result['detail_title']=clean(headings[0].text_content())
        doc=articles[0]
        for related in doc.xpath('.//article'):
            related.drop_tree()
        for field,key in [('event-datetime','detail_date'),('venue','venue'),('administrative-area','town')]:
            nodes=cls(doc,'field--name-field-'+field)
            if len(nodes)==1:
                result[key]=clean(nodes[0].text_content())
        result['public_types']=doc.xpath('.//a[@data-views-filter-name="public_type"]/text()')
        if re.search(r'\b(cancelad[oa]|adiad[oa]|aprazad[oa]|suspendid[oa]|esgotad[oa]s?|completo|pechada)\b',doc.text_content(),re.I):
            result['detail_error']='Check cancellation or availability'
    tickets=[clean(a.text_content()) for a in doc.xpath('.//a[@data-views-filter-name="ticket_type"]')]
    notes=[clean(p.text_content()) for p in cls(doc,'field--name-body') for p in p.xpath('.//p')]
    evidence=[note[:500] for note in notes if re.search(r'inscri|anotarse|prazas?|reserva',note,re.I)]
    if tickets: result['ticket_types']=list(dict.fromkeys(tickets))
    if evidence: result['registration_evidence']=evidence[:5]

    links=set()
    for a in doc.xpath('descendant-or-self::a[@href]'):
        link=urljoin(url,a.get('href'))
        parsed=urlparse(link)
        if (safe_https(link) and parsed.hostname==urlparse(url).hostname
                and parsed.path.lower().endswith('.ics')):
            links.add(link)
    if len(links)!=1:
        return {**result,'detail_error':'missing or ambiguous official calendar link'}
    calendar_url=links.pop()
    result['calendar_url']=calendar_url
    try:
        start,end=library_ics_times(fetch(calendar_url),result)
    except Exception as ex:
        # Keep independent ticket evidence when calendar retrieval or parsing fails.
        return {**result,'detail_error':str(ex)[:250]}
    result['calendar_start']=start.isoformat()
    if end:
        result['calendar_end']=end.isoformat()
    else:
        result['calendar_warning']='Identical start and end; duration unknown'
    return result


def verified_library_event(item,today):
    """Only promote matching official Lugo listing, page and calendar records."""
    if item.get('detail_error') or not item.get('calendar_start'):
        raise ValueError(item.get('detail_error') or 'Missing calendar')
    if not re.fullmatch(r'https://bibliotecas[.]xunta[.]gal/gl/lugo/axenda/[a-z0-9-]+',item['url']):
        raise ValueError('Unexpected library URL')
    if item['title']!=item.get('detail_title') or item['title']!=item.get('calendar_summary'):
        raise ValueError('Library titles do not match')
    venue='Biblioteca Pública de Lugo'
    if (item.get('venue'),item.get('town'),item.get('calendar_location'))!=(venue,'Lugo',venue+', Lugo'):
        raise ValueError('Library venue or municipality mismatch')
    start=datetime.fromisoformat(item['calendar_start'])
    months='xaneiro febreiro marzo abril maio xuño xullo agosto setembro outubro novembro decembro'.split()
    expected=f'{start.day:02} de {months[start.month-1]} {start.year}, {start:%H:%M}'
    if item.get('detail_date')!=expected or start.second or start.date()<today:
        raise ValueError('Library date mismatch or past event')
    tickets=set(item.get('ticket_types',[]))
    evidence=item.get('registration_evidence',[])
    required='Inscrición previa' in tickets
    if tickets-{'Inscrición previa'}!={'Entrada de balde'} or required!=bool(evidence):
        raise ValueError('Unconfirmed library admission conditions')
    if required and not any('inscrición previa' in note.lower() for note in evidence):
        raise ValueError('Missing registration instructions')
    public=set(item.get('public_types',[]))
    audience='unknown'
    if public=={'Público infantil'}: audience='kids'
    elif public=={'Público adulto'}: audience='adult'
    elif public=={'Público infantil','Público adulto'}: audience='family'
    event=base(item['title'],'Lugo',venue,start.date(),item['url'],'Cultura',audience,
               'presencial',today,time=start.strftime('%H:%M'),source_id='library:'+item['url'],
               registration_required=required)
    event['price']=0
    event['summary']={'gl':'Entrada de balde','es':'Entrada gratuita'}
    if required:
        event['summary']={'gl':'Entrada de balde. '+'. '.join(evidence),
                          'es':'Entrada gratuita con inscripción previa. Consulta en la ficha oficial las edades, plazas y condiciones de inscripción.'}
    if item.get('calendar_end'):
        end=datetime.fromisoformat(item['calendar_end'])
        if end.date()!=start.date(): raise ValueError('Multi-day library activity')
        event['end_time']=end.strftime('%H:%M')
    return event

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
            if source['type']=='press_discovery':
                review, stats = discover_press(source, fetch, today, existing)
                info.update(stats)
                events=[]
            elif source['type']=='library_discovery':
                events=[]; review=[]
                info['calendar_details']=0
                info['integration_mode']='verified_details'
                for candidate in discover_library(source,fetch,today):
                    try:
                        candidate=enrich_library_candidate(candidate,fetch)
                        info['calendar_details']+=int('calendar_start' in candidate)
                        events.append(verified_library_event(candidate,today))
                    except Exception as ex:
                        review.append({**candidate,'reason':str(ex)[:250]})
            elif source['type']=='cultura_rss':
                events,review=parse_cultura(fetch(source['url']),today)
                for event in events[:12]:
                    if not event.get('image_url'):
                        try: enrich_cultura_image(event,fetch(event['source_url']))
                        except Exception: pass  # lack of a photo must not unpublish a verified event
            elif source['type']=='coruna_major':
                events=[];review=[];seen=set()
                for page in range(1,5):
                    url=source['url']+('&argPag='+str(page) if page>1 else '')
                    try: found,pending=parse_coruna_major(fetch(url),today);review.extend(pending)
                    except Exception as ex:
                        review.append({'url':url,'status':'pending_review','reason':str(ex)[:250]});continue
                    for event in found:
                        if event['source_id'] in seen: continue
                        seen.add(event['source_id'])
                        try: events.append(verify_coruna_major(event,fetch(event['source_url'])))
                        except Exception as ex: review.append({'title':event['title']['es'],'url':event['source_url'],'status':'pending_review','reason':str(ex)[:250]})
                if not events and review: raise ValueError('no detail-verified Coruña concerts; review required')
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
            if source['type']=='press_discovery':
                # Discovery is not a verified event importer, even on a successful fetch.
                info['status']='partial' if info['articles_analyzed'] else 'error'
                info['integration_mode']='discovery_only'
                if not info['articles_analyzed']:
                    info['error']='No article links extracted; access or parser requires validation'
        except Exception as ex: info['error']=str(ex)[:250]
        report['results'].append(info);print(json.dumps(info,ensure_ascii=False))
    metrics={'matched_existing':0,'possible_duplicates':0}
    incoming=[e for e in incoming if (e.get('end_date') or e['date'])>=today.isoformat()]
    result,added,updated=merge(existing,incoming,review=queue,metrics=metrics)
    errors=validate(result)
    report.update(added=added,updated=updated,total=len(result),active=sum((e.get('end_date') or e['date'])>=today.isoformat() for e in result),archived=sum((e.get('end_date') or e['date'])<today.isoformat() for e in result),**metrics,validation_errors=errors)
    if not dry_run:
        write_json(REPORT,report)
        old_review=json.loads(REVIEW.read_text(encoding='utf-8')) if REVIEW.exists() else []
        # Preserve manual candidates; replace repeated automatic issues by URL + reason.
        unique={(x.get('url'),x.get('reason'),json.dumps(x.get('title'),ensure_ascii=False,sort_keys=True)):x for x in old_review+queue}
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

