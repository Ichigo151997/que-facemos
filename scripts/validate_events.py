#!/usr/bin/env python3
"""Schema and duplicate checks for the public calendar."""
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {'Cultura','Talleres','Ceramica','Artesania','Terapias','Cursos','Natureza','Deporte','Familia','Gastronomia','Tecnoloxia','Outros'}
AUDIENCES = {'adult','kids','family','youth','senior','all'}
MODALITIES = {'presencial','online','mixta'}

def normalized(value):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', value.casefold()) if not unicodedata.combining(c)).split())

def safe_https(url):
    if not isinstance(url,str): return False
    try:
        p = urlparse(url)
        return p.scheme == 'https' and bool(p.hostname) and not p.username and not p.password
    except ValueError:
        return False

def title_text(e):
    t = e.get('title','')
    return t if isinstance(t,str) else (t.get('es') or t.get('gl') or '') if isinstance(t,dict) else ''

def event_key(e):
    # Shared programme URLs can contain multiple activities and sessions.
    return (normalized(title_text(e)), normalized(str(e.get('town',''))),e.get('date'),e.get('time') or '')

def parse_day(s):
    if not isinstance(s,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',s): raise ValueError('not ISO date')
    return date.fromisoformat(s)

def validate(records):
    errors=[]; seen=set(); source_seen=set()
    if not isinstance(records,list): return ['events.json must contain an array']
    for i,e in enumerate(records):
        if not isinstance(e,dict): errors.append(f'event[{i}]: not an object'); continue
        def fail(msg): errors.append(f'event[{i}]: {msg}')
        if not isinstance(title_text(e),str) or not title_text(e).strip(): fail('missing title')
        for field in ('town','venue'):
            if not isinstance(e.get(field),str) or not e[field].strip(): fail('missing '+field)
        try:
            start=parse_day(e.get('date'))
            if e.get('end_date') and parse_day(e['end_date'])<start: fail('end_date before date')
        except ValueError: fail('invalid ISO date')
        try: parse_day(e.get('verified_on'))
        except ValueError: fail('invalid verification date')
        if not safe_https(e.get('source_url')): fail('invalid source URL')
        if e.get('registration_url') and not safe_https(e['registration_url']): fail('invalid registration URL')
        if 'image_path' in e:
            image_path=e.get('image_path')
            if not isinstance(image_path,str) or not re.fullmatch(r'images/events/[a-z0-9][a-z0-9_-]*\.webp',image_path): fail('invalid image path')
            if not isinstance(e.get('image_credit'),str) or not e['image_credit'].strip(): fail('missing image credit')
        if 'original_image_url' in e and not safe_https(e['original_image_url']): fail('invalid original image URL')
        if 'image_url' in e:
            if not safe_https(e['image_url']): fail('invalid image URL')
            if not safe_https(e.get('image_permission_url')): fail('missing image permission URL')
            if not isinstance(e.get('image_credit'),str) or not e['image_credit'].strip(): fail('missing image credit')
        if e.get('verified') is not True: fail('not verified')
        if e.get('category') not in CATEGORIES: fail('invalid category')
        if e.get('audience') not in AUDIENCES: fail('invalid audience')
        if e.get('modality') not in MODALITIES: fail('invalid modality')
        for field in ('time','end_time'):
            if e.get(field) and (not isinstance(e[field],str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',e[field])): fail('invalid '+field)
        price=e.get('price')
        if price is not None and (isinstance(price,bool) or not isinstance(price,(int,float)) or not 0<=price<1e6): fail('invalid price')
        key=event_key(e)
        if key in seen: fail('duplicate title/town/date/time')
        seen.add(key)
        uid=e.get('source_id')
        if uid:
            if uid in source_seen: fail('duplicate source identifier')
            source_seen.add(uid)
    return errors

if __name__=='__main__':
    records=json.loads((ROOT/'events.json').read_text(encoding='utf-8'))
    errors=validate(records)
    print(f'Checked {len(records) if isinstance(records,list) else 0} events: {len(errors)} errors')
    for error in errors: print(error,file=sys.stderr)
    sys.exit(bool(errors))

