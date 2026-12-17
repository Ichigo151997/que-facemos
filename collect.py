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
for src in sources:
 url=src.get("url","")
 if not url.startswith("https://"):continue
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"QueFacemos/0.1 (+public event aggregator)"})
  with urllib.request.urlopen(req,timeout=15) as response:
   xml=response.read(2_000_000)
  root=ET.fromstring(xml)
  entries=root.findall(".//item")
  for item in entries:
   link=(item.findtext("link") or "").strip()
   title=(item.findtext("title") or "").strip()
   if not link or not title or link in seen:continue
   review.append({"title":title,"url":link,"source":src.get("name",""),"status":"pending_review"})
   seen.add(link)
 except Exception as exc:print(f"Source failed: {url}: {exc}")
(ROOT/"review.json").write_text(json.dumps(review,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(f"Sources: {len(sources)}; pending review: {len(review)}; published automatically: 0")
