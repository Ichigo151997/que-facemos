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
CATEGORIES = {'Cultura','Talleres','Ceramica','Artesania','Terapias','Cursos','Natureza','Deporte','Familia','Gastronomia','Tecnoloxia','Outros','Concertos','Teatro','Improvisacion','Cine','Festas','Competicions','Exposicions','Libros','Artes'}
AUDIENCES = {'adult','kids','family','youth','senior','all','unknown'}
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
    errors=[]; seen=set(); source_seen=set(); ids=set()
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
        if 'sessions' in e:
            sessions=e['sessions']
            if not isinstance(sessions,list) or not sessions: fail('invalid sessions')
            else:
                session_keys=set()
                for session in sessions:
                    if not isinstance(session,dict): fail('invalid session'); continue
                    try:
                        day=parse_day(session.get('date'))
                        if not parse_day(e.get('date'))<=day<=parse_day(e.get('end_date') or e.get('date')): fail('session outside event period')
                    except ValueError: fail('invalid session date')
                    for field in ('time','end_time'):
                        value=session.get(field)
                        if value is not None and (not isinstance(value,str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',value)): fail('invalid session '+field)
                    if session.get('end_time') and not session.get('time'): fail('session end without start')
                    if isinstance(session.get('time'),str) and isinstance(session.get('end_time'),str) and session['end_time']<session['time']: fail('reversed session time')
                    key=tuple(str(session.get(k,'')) for k in ('date','time','end_time'))
                    if key in session_keys: fail('duplicate session')
                    session_keys.add(key)
        if 'schedule_note' in e:
            note=e['schedule_note']
            if not isinstance(note,dict) or not all(isinstance(note.get(k),str) and note[k].strip() for k in ('gl','es')): fail('invalid schedule note')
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
        if 'club_logo_path' in e or 'club_logo_url' in e:
            if e.get('category') != 'Deporte' and 'Competicions' not in e.get('tags', []): fail('club logos limited to sporting events')
            if not isinstance(e.get('club_logo_credit'),str) or not e['club_logo_credit'].strip(): fail('missing club logo credit')
            if not safe_https(e.get('club_logo_permission_url')): fail('missing club logo permission URL')
            if 'club_logo_path' in e and (not isinstance(e['club_logo_path'],str) or not re.fullmatch(r'images/clubs/[a-z0-9][a-z0-9_-]*\.webp',e['club_logo_path'])): fail('invalid club logo path')
            if 'club_logo_url' in e and not safe_https(e['club_logo_url']): fail('invalid club logo URL')
        if e.get('verified') is not True: fail('not verified')
        if e.get('category') not in CATEGORIES: fail('invalid category')
        if e.get('scope')=='galicia_major' and e.get('province') not in {'Lugo','A Coruña','Ourense','Pontevedra'}: fail('missing Galician province')
        if 'summary' in e and (not isinstance(e['summary'],dict) or not all(isinstance(e['summary'].get(k),str) and e['summary'][k].strip() for k in ('gl','es'))): fail('invalid bilingual summary')
        if 'additional_sources' in e and (not isinstance(e['additional_sources'],list) or not all(safe_https(url) for url in e['additional_sources'])): fail('invalid additional source')
        if 'audience_groups' in e and (not isinstance(e['audience_groups'],list) or not set(e['audience_groups'])<=AUDIENCES-{'all','unknown'}): fail('invalid additional audience groups')
        if e.get('audience') not in AUDIENCES: fail('invalid audience')
        if e.get('modality') not in MODALITIES: fail('invalid modality')
        for field in ('time','end_time'):
            if e.get(field) and (not isinstance(e[field],str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',e[field])): fail('invalid '+field)
        price=e.get('price')
        if price is not None and (isinstance(price,bool) or not isinstance(price,(int,float)) or not 0<=price<1e6): fail('invalid price')
        key=event_key(e)
        if key in seen: fail('duplicate title/town/date/time')
        seen.add(key)
        if 'id' in e:
            if not isinstance(e['id'],str) or not re.fullmatch(r'qf-[a-f0-9]{24}',e['id']): fail('invalid persistent event id')
            elif e['id'] in ids: fail('duplicate persistent event id')
            else: ids.add(e['id'])
        uid=e.get('source_id')
        if uid:
            if uid in source_seen: fail('duplicate source identifier')
            source_seen.add(uid)
        for alias in e.get('source_aliases',[]):
            if not isinstance(alias,str) or not alias or alias in source_seen: fail('invalid or duplicate source alias')
            else: source_seen.add(alias)
    return errors

if __name__=='__main__':
    records=json.loads((ROOT/'events.json').read_text(encoding='utf-8'))
    errors=validate(records)
    print(f'Checked {len(records) if isinstance(records,list) else 0} events: {len(errors)} errors')
    for error in errors: print(error,file=sys.stderr)
    sys.exit(bool(errors))

