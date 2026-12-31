"""Verify the isolated static output. Hosted mode uses only GET and HEAD."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from urllib.parse import urlsplit,urljoin,unquote
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from html.parser import HTMLParser
import hashlib,json,sys,re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];SITE=ROOT/"public-build"; ORIGIN="https://epistamate.com"
p=json.loads((ROOT/"data/public-boundary.json").read_text());config=json.loads((ROOT/"vercel.json").read_text())
assert config["outputDirectory"]=="public-build" and config["buildCommand"]=="node scripts/build_public_site.mjs"
assert config["git"]["deploymentEnabled"]=={"**":False,"main":True}
files={x.relative_to(SITE).as_posix() for x in SITE.rglob("*") if x.is_file()}
assert files and not any(x.startswith(("data/","docs/","scripts/","api/",".github/","preview/","qa/")) for x in files)
assert set(p["runtime_functions"])=={x.relative_to(ROOT).as_posix() for x in (ROOT/"api").glob("*")}
standalone={e["path"]:e["sha256"] for e in p.get("research_explorers",[])}
assert len(standalone)==len(p.get("research_explorers",[]))
assert set(standalone)<=files
assert all(re.fullmatch(r"insights/research/[^/]+/explorer\.html",x) for x in standalone)
for path in files:
 if path=="insights/research/latest.json":
  registry=json.loads((ROOT/"data/publications.json").read_text())
  reports=sorted([w for w in registry["publications"] if w["standing"]=="published" and w["type"]=="institutional_report"],key=lambda w:(w["title"],w["id"]))
  reports.sort(key=lambda w:(w["date"][:7],w.get("pending_release")=="first_publication",w["date"]),reverse=True)
  expected={"schema_version":1,"reports":[{"title":w["title"],"url":w["canonical_url"],"date":None if w.get("pending_release") else w["date"],"month":w["date"][:7],"pending":bool(w.get("pending_release"))} for w in reports[:6]]}
  assert json.loads((SITE/path).read_text())==expected,path
  continue
 source=(ROOT/path).read_bytes(); served=(SITE/path).read_bytes()
 if path in standalone:
  assert source==served and hashlib.sha256(served).hexdigest()==standalone[path],path
  assert b"data-epistamate-analytics" not in served and b"/_vercel/insights/" not in served,path
  assert not re.search(rb"github\.com/abhishek-sinha-bgl/epistamate-article-research|/mnt/data/|/vercel/|intelligence-exploration/|website-exploration/",served,re.I),path
 elif path.endswith(".html") and not re.fullmatch(r"google[0-9a-f]+\.html",path):
  snippets=re.findall(rb'<script data-epistamate-analytics>.*?</script>',served)
  assert len(snippets)==1 and b'["epistamate.com","www.epistamate.com"].includes(location.hostname)' in snippets[0] and b'/_vercel/insights/script.js' in snippets[0],path
  # Exactly the accepted six-link institutional navigation may be projected.
  nav_pattern=rb'(<(div|nav)\b[^>]*\bclass="nav-links"[^>]*>)[\s\S]*?</\2>'
  nav_links=[("/commissioned-research.html","Commissioned Research"),("/insights/research/","Research"),("/insights/","Insights"),("/intellectual-network.html","Our Network"),("/possibilities.html","Possibilities"),("/about.html","About")]
  active=None if path=="index.html" else "/insights/research/" if path.startswith("insights/research/") else "/insights/" if path.startswith("insights/") else "/"+path
  def project_nav(m):
   tag=m.group(2)
   body=''.join('<a href="'+u+'"'+(' aria-current="page"' if u==active else '')+'>'+t+'</a>' for u,t in nav_links).encode()
   return m.group(1)+body+b"</"+tag+b">"
  assert served.replace(snippets[0],b'',1)==re.sub(nav_pattern,project_nav,source),path
 else:
  assert source==served,path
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
negative=["/data/research-explorer-guides.json","/scripts/research-explorer-discovery.mjs","/scripts/generate_research_explorer_discovery.mjs","/data/intellectual-network.json","/templates/intellectual-network.html","/scripts/generate_intellectual_network.mjs","/data/publications.json","/data/publication-editorial.json","/data/public-boundary.json","/docs/industry-report-release-manifest.json","/docs/PUBLICATION_DISCOVERY_REGISTRY.md","/scripts/generate_publications.mjs","/scripts/build_public_site.mjs","/.github/workflows/insights-preview-qa.yml","/epistamate-contact-logger.gs","/reply-template.txt","/README.md","/vercel.json","/preview/organisational-intelligence/index.html","/qa/research-growth.html","/api/research.js","/api/verdict.js","/insights/research/banking-financial-intermediation-age-of-ai/portfolio-cover.svg"]
if not p["public_information"]:negative.extend(["/insights/public-information/v1/publications.json","/insights/public-information/v1/index.json","/insights/public-information/v1/offerings.json","/insights/public-information/v1/schema.json","/insights/public-information/v1/updates.atom"])
if not p["agent_navigation"]:negative.append("/llms.txt")
negative.append("/nonexistent-boundary-control-20261212")
for u in negative:assert u.lstrip("/") not in files,u
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def list_directory(self,path):self.send_error(404);return None
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(SITE)));Thread(target=server.serve_forever,daemon=True).start()
hosted="--hosted" in sys.argv
origin=sys.argv[sys.argv.index("--hosted")+1] if hosted else "http://127.0.0.1:"+str(server.server_port)
def get(path,method="GET"):
 try:
  with urlopen(Request(origin+path,method=method,headers={"User-Agent":"Epistamate release boundary QA/1.0"}),timeout=20) as r:return r.status,r.headers,r.read()
 except HTTPError as e:return e.code,e.headers,e.read()
def method_guard(status,headers,body):
 return (status==405 and headers.get("Content-Type","").split(";")[0]=="application/json"
         and headers.get("Access-Control-Allow-Methods")=="POST, OPTIONS"
         and body==b'{"error":"Method not allowed"}')
for f in sorted(files):
 route="/"+f
 if f.endswith("/index.html"):route="/"+f.removesuffix("index.html")
 elif f=="index.html":route="/"
 status,headers,data=get(route)
 assert status==200,(f,status)
 assert hashlib.sha256(data).digest()==hashlib.sha256((SITE/f).read_bytes()).digest(),f
negative_results=[]
source_aliases={"/api/research.js":"/api/research","/api/verdict.js":"/api/verdict"}
for path in negative:
 status,headers,body=get(path)
 if hosted and path in source_aliases and status==405:
  normal=get(source_aliases[path])
  assert method_guard(status,headers,body) and method_guard(*normal) and body==normal[2],(path,status)
  disposition="matching function method guard; no source response"
 elif hosted:
  assert status==404 and headers.get("x-vercel-error")=="NOT_FOUND" and b"NOT_FOUND" in body,(path,status)
  disposition="Vercel NOT_FOUND"
 else:
  assert status==404,(path,status)
  disposition="local static exclusion"
 negative_results.append({"path":path,"status":status,"disposition":disposition})
if hosted:
 for path in ("/api/research","/api/verdict"):
  assert method_guard(*get(path)),path
  status,headers,body=get(path,"HEAD")
  assert status==405 and not body,(path,status)
server.shutdown()
result={"static_files":len(files),"positive_http":len(files),"negative_http":len(negative),"negative_results":negative_results,"local_reference_failures":missing,"api_source_paths_retained":p["runtime_functions"],"hosted":hosted,"origin":origin,"limitation":"Local static output test does not emulate Vercel functions or platform routing; hosted GET/HEAD only, no POST."}
(ROOT/"qa").mkdir(exist_ok=True);(ROOT/"qa"/"public-boundary-results.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
