#!/usr/bin/env python3
"""Revisa fuentes RSS configuradas; NO publica automáticamente eventos sin validar."""
import json, pathlib, urllib.request, xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parent
def load(name,default):
 try:return json.loads((ROOT/name).read_text(encoding="utf-8"))
 except (FileNotFoundError,ValueError):return default
sources=load("sources.json",{}).get("sources",[])
review=load("review.json",[])
seen={x.get("url") for x in review if isinstance(x,dict)}
seen.update(x.get("source_url") for x in load("events.json",[]) if isinstance(x,dict))
for src in sources:
 url=src.get("url","")
 if not url.startswith("https://"):continue
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"QueFacemos/0.1 (+public event aggregator)"})
  with urllib.request.urlopen(req,timeout=15) as response:
   xml=response.read(2_000_000)
  root=ET.fromstring(xml)
  entries=root.findall(".//item")
  # También admite Atom, sin dar por verificados sus registros.
  if not entries: entries=root.findall(".//{http://www.w3.org/2005/Atom}entry")
  for item in entries:
   link=(item.findtext("link") or "").strip()
   if not link:
    atom_link=item.find("{http://www.w3.org/2005/Atom}link")
    link=(atom_link.get("href","") if atom_link is not None else "").strip()
   title=(item.findtext("title") or item.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
   if not link.startswith("https://") or not title or link in seen:continue
   review.append({"title":title,"url":link,"source":src.get("name",""),"status":"pending_review"})
   seen.add(link)
 except Exception as exc:print(f"Source failed: {url}: {exc}")
(ROOT/"review.json").write_text(json.dumps(review,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"Sources: {len(sources)}; pending review: {len(review)}; published automatically: 0")
