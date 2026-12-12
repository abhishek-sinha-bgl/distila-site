"""Bounded production GET/HEAD observations; never POST or retrieve confidential material."""
import urllib.request, urllib.error, json, concurrent.futures
origin="https://epistamate.com"
paths=["/","/insights/research/","/insights/publications/","/insights/publications/?type=institutional_report&industry=Banking","/insights/research/banking-financial-intermediation-age-of-ai/","/robots.txt","/sitemap.xml","/data/publications.json","/data/publication-editorial.json","/docs/PUBLICATION_DISCOVERY_REGISTRY.md","/docs/industry-report-release-manifest.json","/scripts/generate_publications.mjs","/.github/workflows/insights-preview-qa.yml","/epistamate-contact-logger.gs","/reply-template.txt","/api/research","/api/verdict","/llms.txt","/insights/public-information/v1/publications.json"]
def probe(path):
 # HEAD only for operational endpoints; GET metadata only for other public paths.
 method="HEAD" if path.startswith("/api/") else "GET"
 req=urllib.request.Request(origin+path,method=method,headers={"User-Agent":"Epistamate-bounded-public-audit/1.0"})
 try:
  with urllib.request.urlopen(req,timeout=12) as r:
   # Only retain a body hash for catalogue comparison. No operational file content recorded.
   import hashlib
   digest=hashlib.sha256(r.read()).hexdigest() if path.startswith("/insights/publications/") else None
   return {"path":path,"method":method,"status":r.status,"final_url":r.url,"type":r.headers.get("Content-Type"),"length":r.headers.get("Content-Length"),"hash":digest}
 except urllib.error.HTTPError as e:return {"path":path,"method":method,"status":e.code,"final_url":e.url}
 except Exception as e:return {"path":path,"method":method,"error":type(e).__name__+": "+str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:print(json.dumps(list(pool.map(probe,paths)),indent=2))
