"""Check actual hosted preview and external DOI endpoints. No authentication bypass."""
import hashlib,json,sys,urllib.request,urllib.error, re, time, socket, xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]
origin=sys.argv[1].rstrip("/")
external_only="--external-only" in sys.argv
expected="156d471cca0d20a3ae106aff2e2b73d83f2eb4a186405e97aadb782f492445bc"
base="/insights/research/"
paths=["/","/about.html","/insights/","/insights/articles/",base]+[base+s+"/" for s in ("banking-financial-intermediation-age-of-ai","power-sector-ai-changing-economics-electricity","oil-and-gas-engineering-innovation-and-ai","ai-automotive-engineering-manufacturing","ai-evolving-telecommunications-business","reimagining-job-roles-and-families","dcbr-engine","regwatch","governed-research-state")]
paths.extend(["/insights/publications/","/commissioned-research.html","/possibilities.html"])
paths.extend(["/insights/articles/archive.html","/insights/articles/industry-insights/","/insights/articles/industry-insights/automotive/","/insights/articles/industry-insights/telecommunications/","/insights/articles/industry-insights/automotive/ai-automotive-manufacturing.html","/insights/articles/industry-insights/telecommunications/ai-telecom-networks.html","/insights/articles/ai-amplification-vs-corroboration.html","/insights/articles/when-ai-changes-world-around-enterprise.html"])
results=[];failures=[]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def get(url,redirect=True):
    op=urllib.request.build_opener() if redirect else urllib.request.build_opener(NoRedirect())
    req=urllib.request.Request(url,headers={"User-Agent":"Epistamate publication release verification/1.0"})
    try:
        with op.open(req,timeout=12) as res:return res.status,res.geturl(),dict(res.headers.items()),res.read()
    except urllib.error.HTTPError as e:return e.code,e.geturl(),dict(e.headers.items()),b""
def run(name,url,check,redirect=True):
    try:
        # Retry transient transport timeouts without weakening destination assertions.
        for attempt in range(3):
            try:
                status,final,headers,body=get(url,redirect)
                break
            except (TimeoutError,socket.timeout,urllib.error.URLError):
                if attempt==2: raise
                time.sleep(2*(attempt+1))
        ok=check(status,final,headers,body)
        row={"name":name,"url":url,"status":status,"final":final,"ok":bool(ok)}
    except Exception as e: row={"name":name,"url":url,"ok":False,"error":str(e)}
    results.append(row)
    if not row["ok"]:failures.append(row)
    return row
class Page(HTMLParser):
    def __init__(self,body):
        super().__init__();self.meta={};self.links=[];self.canonical=[];self.feed(body.decode("utf-8"))
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="meta": self.meta[a.get("name",a.get("property",""))]=a.get("content","")
        if tag=="link" and a.get("rel")=="canonical": self.canonical.append(a.get("href"))
        if tag=="a": self.links.append(a)
def hosted_page(status,final,headers,body,path):
    if status!=200 or urlsplit(final).hostname!=urlsplit(origin).hostname: return False
    doc=Page(body)
    # The public build applies the accepted institutional navigation and
    # analytics projections. Compare to that deterministic release artifact,
    # not to the pre-projection editorial source.
    local=ROOT/"public-build"/path.lstrip("/")
    if path.endswith("/"): local=local/"index.html"
    expected_doc=Page(local.read_bytes())
    if doc.canonical!=expected_doc.canonical or doc.meta.get("robots")!=expected_doc.meta.get("robots"):return False
    if path=="/insights/publications/" and "noindex" not in expected_doc.meta.get("robots","").lower():
        if any(k.lower()=="x-robots-tag" and "noindex" in v.lower() for k,v in headers.items()):return False
    footer_pattern=rb'<div class="footer-links">([\s\S]*?)</div>'
    actual_footer=re.search(footer_pattern,body)
    expected_footer=re.search(footer_pattern,local.read_bytes())
    if not actual_footer or not expected_footer or actual_footer.group(1)!=expected_footer.group(1): return False
    if path.startswith("/insights/articles/"):
        pattern=rb'<(?:div|nav)\b[^>]*class="nav-links"[^>]*>([\s\S]*?)</(?:div|nav)>'
        actual_nav=re.search(pattern,body)
        local_nav=re.search(pattern,local.read_bytes())
        if not actual_nav or not local_nav or actual_nav.group(1)!=local_nav.group(1):return False
    if path.startswith("/insights/"):
        if doc.meta.get("og:url")!=expected_doc.meta.get("og:url"):return False
    if path.startswith(base) and path!=base:
        for k in ("citation_title","citation_author","citation_publication_date","citation_doi","citation_pdf_url"):
            if doc.meta.get(k)!=expected_doc.meta.get(k):return False
        if b"publication-abstract" not in body:return False
        pattern=rb'<script type="application/ld\+json">(.*?)</script>'
        if [json.loads(x) for x in re.findall(pattern,body,re.S)]!=[json.loads(x) for x in re.findall(pattern,local.read_bytes(),re.S)]:return False
    if path==base:
        if b"Epistamate Research</h1>" not in body or body.count(b"research-editorial-card")!=3 or body.count(b'class="publication-feature')!=min(json.loads((ROOT/"data/publication-editorial.json").read_text())["research_latest_limit"],sum(p["type"]=="institutional_report" and p["standing"]=="published" for p in json.loads((ROOT/"data/publications.json").read_text())["publications"])):return False
        if doc.meta.get("og:image")!="https://epistamate.com/insights/research/social.jpg":return False
    # Require the exact deterministic build for every inspected page, including
    # the three institutional pages and all discovery/metadata representations.
    if body!=local.read_bytes():return False
    if path.endswith("/telecommunications/"):
        if b"telecommunications" not in body.lower():return False
    return True
def sitemap_ok(s,f,h,b):
    if s!=200:return False
    try:
        loc=lambda root:[x.text for x in root.iter() if x.tag.endswith("}loc")]
        return loc(ET.fromstring(b))==loc(ET.parse(ROOT/"sitemap.xml").getroot())
    except Exception:return False
if not external_only:
    # Wait for the new production release, not an older deployment.
    for attempt in range(12):
        try:
            s,f,h,b=get(origin+base)
            if hosted_page(s,f,h,b,base):break
        except Exception:pass
        if attempt<11:time.sleep(10)
    for path in paths:
        run("hosted page",origin+path,lambda s,f,h,b,p=path:hosted_page(s,f,h,b,p))
    run("hosted sitemap",origin+"/sitemap.xml",sitemap_ok)
    run("hosted Research sharing artwork",origin+base+"social.jpg",lambda s,f,h,b:s==200 and hashlib.sha256(b).hexdigest()==hashlib.sha256((ROOT/"insights/research/social.jpg").read_bytes()).hexdigest())
    pdf=base+"reimagining-job-roles-and-families/report.pdf"
    run("hosted PDF exact bytes",origin+pdf,lambda s,f,h,b:s==200 and "application/pdf" in h.get("Content-Type",h.get("content-type","")).lower() and hashlib.sha256(b).hexdigest()==expected)
    for slug,record in json.loads((ROOT/"docs/industry-report-release-manifest.json").read_text()).items():
        run("hosted industry PDF exact bytes",origin+base+slug+"/report.pdf",lambda s,f,h,b,r=record:s==200 and "application/pdf" in h.get("Content-Type",h.get("content-type","")).lower() and len(b)==r["pdf_bytes"] and hashlib.sha256(b).hexdigest()==r["pdf_sha256"])
        for name, digest in record["artwork"].items():
            run("hosted industry artwork exact bytes",origin+base+slug+"/"+name,lambda s,f,h,b,d=digest:s==200 and hashlib.sha256(b).hexdigest()==d)
    for rel,record in json.loads((ROOT/"docs/portfolio-display-artwork.json").read_text()).items():
        run("hosted portfolio presentation artwork",origin+"/"+rel,lambda s,f,h,b,r=record:s==200 and hashlib.sha256(b).hexdigest()==r["sha256"])
    for red in json.loads((ROOT/"vercel.json").read_text())["redirects"]:
        if red["source"].startswith("/blog"):
            run("hosted permanent redirect",origin+red["source"],lambda s,f,h,b,d=red["destination"]:s in (301,308) and urlsplit(h.get("Location",h.get("location",""))).path==d,False)
for record in ("19204972","19301680","23188285","23100100"):
    run("DOI destination","https://doi.org/10.5281/zenodo."+record,lambda s,f,h,b,n=record:s==200 and urlsplit(f).hostname in ("zenodo.org","www.zenodo.org") and (n in urlsplit(f).path or ("10.5281/zenodo."+n).encode() in b))
    run("Zenodo record","https://zenodo.org/records/"+record,lambda s,f,h,b,n=record:s==200 and n in urlsplit(f).path)
summary={"origin":origin,"checks":results,"failures":failures}
(ROOT/"qa").mkdir(exist_ok=True);(ROOT/"qa"/"hosted-results.json").write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2));sys.exit(bool(failures))
