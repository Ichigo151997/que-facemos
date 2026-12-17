"""Generate public-only static distribution for Cloudflare Pages."""
from pathlib import Path
from shutil import copy2
import json
from validate_events import validate
ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'dist'
files=['index.html','style.css','app.js','hero.webp','events.json','directory.json','_headers']
errors=validate(json.loads((ROOT/'events.json').read_text()))
if errors: raise SystemExit('\n'.join(errors))
DIST.mkdir(exist_ok=True)
for path in files: copy2(ROOT/path,DIST/path)
print(f'Built {len(files)} public files into {DIST}')
