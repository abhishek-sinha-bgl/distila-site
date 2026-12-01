"""Check actual hosted preview and external DOI endpoints. No authentication bypass."""
import hashlib,json,sys,urllib.request,urllib.error
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
origin=sys.argv[1].rstrip("/")
expected="d58d9fd6ac561f9d9dcc77415f62c22b17e11105527abd74a73fa1448fe6490c"
base="/insights/research/"
paths=["/","/insights/","/insights/articles/",base]+[base+s+"/" for s in ("reimagining-job-roles-and-families","dcbr-engine","regwatch","governed-research-state")]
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
        status,final,headers,body=get(url,redirect)
        ok=check(status,final,headers,body)
        row={"name":name,"url":url,"status":status,"final":final,"ok":bool(ok)}
    except Exception as e: row={"name":name,"url":url,"ok":False,"error":str(e)}
    results.append(row)
    if not row["ok"]:failures.append(row)
    return row
for path in paths:
    run("hosted page",origin+path,lambda s,f,h,b,p=path:s==200 and ("https://epistamate.com"+p).encode() in b and (b"publication-abstract" in b if p.startswith(base) and p!=base else True))
run("hosted sitemap",origin+"/sitemap.xml",lambda s,f,h,b:s==200 and b"/insights/research/governed-research-state/" in b)
pdf=base+"reimagining-job-roles-and-families/report.pdf"
run("hosted PDF exact bytes",origin+pdf,lambda s,f,h,b:s==200 and hashlib.sha256(b).hexdigest()==expected)
# Test all deployed mappings only if the hosted site is reachable; protected previews are a blocker.
if results[0]["ok"]:
    for red in json.loads((ROOT/"vercel.json").read_text())["redirects"]:
        if red["source"].startswith("/blog"):
            run("hosted permanent redirect",origin+red["source"],lambda s,f,h,b,d=red["destination"]:s in (301,308) and urlsplit(h.get("Location",h.get("location",""))).path==d,False)
for record in ("19204972","19301680","23188285","23100100"):
    run("DOI destination","https://doi.org/10.5281/zenodo."+record,lambda s,f,h,b,n=record:s==200 and urlsplit(f).hostname in ("zenodo.org","www.zenodo.org") and (n in urlsplit(f).path or ("10.5281/zenodo."+n).encode() in b))
    run("Zenodo record","https://zenodo.org/records/"+record,lambda s,f,h,b,n=record:s==200 and n in urlsplit(f).path)
summary={"origin":origin,"checks":results,"failures":failures}
(ROOT/"qa").mkdir(exist_ok=True);(ROOT/"qa"/"hosted-results.json").write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2));sys.exit(bool(failures))
