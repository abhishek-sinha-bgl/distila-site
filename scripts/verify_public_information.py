import json, copy, re, subprocess, sys, hashlib
from pathlib import Path
from html import unescape
from xml.etree import ElementTree as ET
from generate_public_information import compare, atom, ROOT, PREFIX
d=json.loads((ROOT/PREFIX.lstrip("/")/"publications.json").read_text())
r=json.loads((ROOT/"data/publications.json").read_text())
offers=json.loads((ROOT/PREFIX.lstrip("/")/"offerings.json").read_text())
by={p["id"]:p for p in d["publications"]}
assert len(by)==len(r["publications"])
assert {p["id"] for p in r["publications"] if p["standing"]=="published"}==set(by)
assert len([p for p in by.values() if p["type"]=="institutional_report"])==6
assert all(p["abstract"] and p["citation"] and p["rights"] for p in by.values() if p["type"]=="institutional_report")
assert len(offers["offerings"])==4
# Recursive allowlist against leaking internal provenance or build paths.
def walk(x):
 if isinstance(x,dict):
  for k,v in x.items():
   assert k not in {"source","manifest","manifest_revision","path","metadata_basis","local_aliases"}
   walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(d);walk(offers)
assert not any("/docs/" in p or "/data/" in p for p in re.findall(r"https?://[^\"\s]+",json.dumps(d)))
ns={"a":"http://www.w3.org/2005/Atom"}
feed=ET.fromstring((ROOT/PREFIX.lstrip("/")/"updates.atom").read_text())
assert len(feed.findall("a:entry",ns))==len(by)
assert all(e.find("a:category",ns).attrib["term"]=="baseline_inventory" for e in feed.findall("a:entry",ns))
b="banking-financial-intermediation-age-of-ai"; p=by[b];assert p["publication_date"]=="2026-12-10" and p["editions"][0]["label"]=="1.0"
assert p["editions"][0]["artifacts"][0]["sha256"]=="7b083d688eeced5ce002089df011eaa52a6ce96fe7747a769271dfeff4fdfb3e"
assert by["governed-research-state"]["editions"][1]["doi"]=="10.5281/zenodo.23100100"
assert by["governed-research-state"]["review_status"]=="Unreviewed technical paper"
assert not compare(d,copy.deepcopy(d))
def mutate(f):
 n=copy.deepcopy(d);p=next(x for x in n["publications"] if x["id"]==b);f(p,n);return compare(d,n)
assert mutate(lambda p,n:p["presentation"].update(cover_sha256="fixture"))==[(b,"presentation_changed")]
assert mutate(lambda p,n:p["editions"][0]["artifacts"][0].update(sha256="fixture"))==[(b,"artifact_or_edition_metadata_changed_review_reason")]
assert mutate(lambda p,n:p.update(current_edition_id="fixture-v2"))==[(b,"edition_changed_review_substance")]
assert mutate(lambda p,n:n["publications"].append(dict(p,id="fixture-new")))==[("fixture-new","new_publication")]
assert mutate(lambda p,n:p.update(summary="fixture"))==[(b,"public_metadata_changed")]
# Compare the actual generated catalogue search terms with richer approved metadata.
html=(ROOT/"insights/publications/index.html").read_text()
cards={m[0]:unescape(m[1]) for m in re.findall(r'id="publication-([^"]+)"[^>]*data-search="([^"]*)"',html)}
assert len(cards)==len(by)
queries=["financial intermediation","deposits funding","grid capacity","engineering capacity","decision continuity","job grades","credit assessment","network capabilities","insurance","human oversight","risk-bearing","regulatory intelligence"]
out=[]
for q in queries:
 terms=q.lower().split()
 a=[id for id,s in cards.items() if all(w in s for w in terms)]
 c=[p["id"] for p in by.values() if all(w in " ".join([p["title"],p["summary"],p["abstract"] or "",*p["themes"],*p["industries"]]).lower() for w in terms)]
 out.append({"query":q,"catalogue":a,"projection_literal":c})
print(json.dumps({"code_checks":"PASS","records":len(by),"reports":6,"offers":4,"feed_entries":len(feed.findall("a:entry",ns)),"bytes":{"catalogue_html":len(html.encode()),"projection_json":(ROOT/PREFIX.lstrip("/")/"publications.json").stat().st_size},"literal_comparison":out},indent=2))
