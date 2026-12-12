"""Verify the isolated static output. Hosted mode uses only GET and HEAD."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from urllib.parse import urlsplit,urljoin,unquote
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from html.parser import HTMLParser
import hashlib,json,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];SITE=ROOT/"public-build"; ORIGIN="https://epistamate.com"
p=json.loads((ROOT/"data/public-boundary.json").read_text());config=json.loads((ROOT/"vercel.json").read_text())
assert config["outputDirectory"]=="public-build" and config["buildCommand"]=="node scripts/build_public_site.mjs"
assert config["git"]["deploymentEnabled"]=={"**":False,"main":True}
files={x.relative_to(SITE).as_posix() for x in SITE.rglob("*") if x.is_file()}
assert files and not any(x.startswith(("data/","docs/","scripts/","api/",".github/","preview/","qa/")) for x in files)
assert set(p["runtime_functions"])=={x.relative_to(ROOT).as_posix() for x in (ROOT/"api").glob("*")}
for path in files:
 assert (ROOT/path).read_bytes()==(SITE/path).read_bytes(),path
redirects={r["source"].lstrip("/"):r["destination"].lstrip("/") for r in config["redirects"]}
def localpath(url,base):
 u=urlsplit(urljoin(ORIGIN+base,url))
 if u.scheme not in ("http","https") or u.hostname not in ("epistamate.com","www.epistamate.com"):return None
 q=unquote(u.path).lstrip("/")
 q=redirects.get(q,q)
 if not q or q.endswith("/"):q+="index.html"
 return q
class Links(HTMLParser):
 def __init__(self):super().__init__();self.urls=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  for k in ("src","href","poster"):
   if k in a:self.urls.append(a[k])
  if tag=="meta" and a.get("property") in ("og:image","og:url"):self.urls.append(a.get("content",""))
missing=[]
for f in sorted(files):
 if not f.endswith(".html"):continue
 parser=Links();parser.feed((SITE/f).read_text())
 for url in parser.urls:
  if not url or url.startswith(("#","mailto:","tel:","javascript:","data:","${")):continue
  q=localpath(url,"/"+f)
  if q and q not in files and q+"/index.html" not in files and q not in ("api/research","api/verdict"):missing.append([f,url,q])
assert not missing,missing[:30]
sitemap=ET.parse(SITE/"sitemap.xml")
for loc in sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
 q=localpath(loc.text,"/")
 assert q in files or q+"/index.html" in files,loc.text
for red in config["redirects"]:
 q=localpath(red["destination"],"/");assert q in files or q+"/index.html" in files,red
negative=["/data/publications.json","/data/publication-editorial.json","/data/public-boundary.json","/docs/industry-report-release-manifest.json","/docs/PUBLICATION_DISCOVERY_REGISTRY.md","/scripts/generate_publications.mjs","/scripts/build_public_site.mjs","/.github/workflows/insights-preview-qa.yml","/epistamate-contact-logger.gs","/reply-template.txt","/README.md","/vercel.json","/preview/organisational-intelligence/index.html","/qa/research-growth.html","/api/research.js","/api/verdict.js","/insights/research/banking-financial-intermediation-age-of-ai/portfolio-cover.svg"]
if not p["public_information"]:negative.extend(["/insights/public-information/v1/publications.json","/insights/public-information/v1/index.json"])
if not p["agent_navigation"]:negative.append("/llms.txt")
for u in negative:assert u.lstrip("/") not in files,u
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def list_directory(self,path):self.send_error(404);return None
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(SITE)));Thread(target=server.serve_forever,daemon=True).start()
hosted="--hosted" in sys.argv
origin=sys.argv[sys.argv.index("--hosted")+1] if hosted else "http://127.0.0.1:"+str(server.server_port)
def get(path,method="GET"):
 try:
  with urlopen(Request(origin+path,method=method,headers={"User-Agent":"Epistamate release boundary QA/1.0"}),timeout=20) as r:return r.status,r.read()
 except HTTPError as e:return e.code,b""
for f in sorted(files):
 route="/"+f
 if f.endswith("/index.html"):route="/"+f.removesuffix("index.html")
 elif f=="index.html":route="/"
 status,data=get(route)
 assert status==200,(f,status)
 if not hosted or not f.endswith(".html"):assert hashlib.sha256(data).digest()==hashlib.sha256((SITE/f).read_bytes()).digest(),f
for path in negative:
 status,_=get(path)
 assert status in (403,404,410),(path,status)
if hosted:
 for path in ("/api/research","/api/verdict"):
  status,_=get(path,"HEAD");assert status==405,(path,status)
server.shutdown()
result={"static_files":len(files),"positive_http":len(files),"negative_http":len(negative),"local_reference_failures":missing,"api_source_paths_retained":p["runtime_functions"],"hosted":hosted,"origin":origin,"limitation":"Local static output test does not emulate Vercel functions or platform routing; hosted HEAD only, no POST."}
(ROOT/"qa").mkdir(exist_ok=True);(ROOT/"qa"/"public-boundary-results.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
