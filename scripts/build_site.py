"""Generate public-only static distribution for Cloudflare Pages."""
from pathlib import Path
from shutil import copy2
import json
from validate_events import validate
ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'dist'
files=['index.html','style.css','app.js','community.js','home.js','hero.webp','events.json','directory.json','_headers']
records=json.loads((ROOT/'events.json').read_text())
errors=validate(records)
if errors: raise SystemExit('\n'.join(errors))
photo_names='concert books craft family food nature sport technology course heritage theatre christmas photography pottery wellbeing traditional'.split()
files.extend(f'images/activities/{name}.webp' for name in photo_names)
for event in records:
    path=event.get('image_path')
    if path:
        if not (ROOT/path).is_file(): errors.append(f'Missing event photo: {path}')
        elif path not in files: files.append(path)
if errors: raise SystemExit('\n'.join(errors))
DIST.mkdir(exist_ok=True)
for path in files:
    (DIST/path).parent.mkdir(parents=True,exist_ok=True)
    copy2(ROOT/path,DIST/path)
print(f'Built {len(files)} public files into {DIST}')

