"""Fail-closed release checks. --preview records blockers without allowing release."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import hashlib, json, sys, re, xml.etree.ElementTree as ET
from html import unescape
ROOT=Path(__file__).resolve().parents[1]
BASE="/insights/research/"
SLUGS={"banking-financial-intermediation-age-of-ai":None,"power-sector-ai-changing-economics-electricity":None,"oil-and-gas-engineering-innovation-and-ai":None,"ai-automotive-engineering-manufacturing":None,"ai-evolving-telecommunications-business":None,"reimagining-job-roles-and-families":None,"dcbr-engine":"10.5281/zenodo.19204972","regwatch":"10.5281/zenodo.19301680","governed-research-state":"10.5281/zenodo.23188285"}
SITE="https://epistamate.com"
EXPECTED="156d471cca0d20a3ae106aff2e2b73d83f2eb4a186405e97aadb782f492445bc"
errors=[]; blockers=[]
def check(ok,message,target=errors):
    if not ok: target.append(message)
def file_for(route):
    p=ROOT/unquote(route).lstrip("/")
    return p/"index.html" if p.is_dir() or route.endswith("/") else p
class Page(HTMLParser):
    def __init__(self,p):
        super().__init__(); self.p=p; self.tags=[]; self.ids=set(); self.meta={}; self.canonical=[]; self.feed(p.read_text())
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.tags.append((tag,a))
        if a.get("id"): self.ids.add(a["id"])
        if tag=="meta": self.meta[a.get("name",a.get("property",""))]=a.get("content","")
        if tag=="link" and a.get("rel")=="canonical": self.canonical.append(a.get("href"))
    def elements(self,tag): return [a for t,a in self.tags if t==tag]
    def local(self,href):
        u=urlsplit(href)
        if u.netloc and u.netloc!="epistamate.com" or u.scheme and u.scheme not in ("http","https"): return None
        if not u.path: return self.p
        if u.path.startswith("/"): return file_for(u.path)
        p=(self.p.parent/unquote(u.path)).resolve()
        return p/"index.html" if p.is_dir() else p
pdf=file_for(BASE+"reimagining-job-roles-and-families/report.pdf")
check(pdf.is_file() and pdf.stat().st_size==1867723 and hashlib.sha256(pdf.read_bytes()).hexdigest()==EXPECTED,"Approved PDF missing or identity mismatch")
redirects=json.loads((ROOT/"vercel.json").read_text())["redirects"]
old=[r for r in redirects if r["source"].startswith("/blog")]
check(len(old)==39,"Expected 39 legacy redirects")
for r in old: check(r.get("permanent") and file_for(urlsplit(r["destination"]).path).is_file(),"Invalid redirect: "+str(r))
check(not (ROOT/"blog").exists(),"Legacy blog directory still present")
urls=[x.text for x in ET.parse(ROOT/"sitemap.xml").iter() if x.tag.endswith("}loc")]
check(len(urls)==len(set(urls)),"Duplicate sitemap URLs")
for u in urls: check(not urlsplit(u).path.startswith("/blog") and file_for(urlsplit(u).path).is_file(),"Invalid sitemap URL: "+u)
catalog=Page(file_for(BASE))
catalog_links={a.get("href") for a in catalog.elements("a")}
registry=json.loads((ROOT/"data/publications.json").read_text())["publications"]
editorial=json.loads((ROOT/"data/publication-editorial.json").read_text())
registry_by_id={p["id"]:p for p in registry}
research_reports=sorted(sorted((p for p in registry if p["type"]=="institutional_report" and p["standing"]=="published"),key=lambda p:(p["title"],p["id"])),key=lambda p:(p["date"][:7],p.get("pending_release")=="first_publication",p["date"]),reverse=True)
latest_reports=research_reports[:editorial["research_latest_limit"]]
for work in research_reports:
    SLUGS.setdefault(work["id"],None)
for slug,doi in SLUGS.items():
    route=BASE+slug+"/"; p=file_for(route)
    check(p.is_file(),"Missing detail "+route)
    if not p.is_file(): continue
    page=Page(p); meta=page.meta; canonical=SITE+route
    check(route in catalog_links or (slug in registry_by_id and registry_by_id[slug]["type"]=="institutional_report" and slug not in {p["id"] for p in latest_reports}),"No research discovery route: "+route)
    check(page.canonical==[canonical] and meta.get("og:url")==canonical,"Canonical/OG URL mismatch: "+route)
    pending=registry_by_id.get(slug,{}).get("pending_release")
    for key in ("citation_title","citation_author","citation_publication_date","og:title","og:description","og:image","twitter:card"): check((key=="citation_publication_date" and pending=="first_publication" and key not in meta) or bool(meta.get(key)),f"Missing {key}: {route}")
    check(len(page.elements("h1"))==1,"Expected one H1: "+route)
    status=[a.get("data-abstract-status") for _,a in page.tags if "data-abstract-status" in a]
    verified=status==["verified"]
    check(verified,"Abstract not verified: "+route,blockers)
    check((canonical in urls)==verified,"Sitemap inclusion differs from verified status: "+route)
    check(("noindex" in meta.get("robots",""))==(bool(pending) or not verified),"Robots status inconsistent: "+route)
    image=page.local(meta.get("og:image",""))
    check(image is not None and image.is_file(),"Missing social image: "+route,blockers)
    if not doi:
        check(meta.get("citation_pdf_url")==canonical+"report.pdf","Missing or incorrect local PDF citation URL: "+route)
    if doi:
        check(meta.get("citation_doi")==doi and any(a.get("href")=="https://doi.org/"+doi for a in page.elements("a")),"DOI mismatch: "+route)
    else:
        links={a.get("id"):a for a in page.elements("a")}
        read=links.get("read-pdf",{}); down=links.get("download-pdf",{})
        check(read.get("href")==route+"report.pdf" and "download" not in read,"Read PDF action invalid")
        check(down.get("href")==route+"report.pdf" and "download" in down,"Download PDF action invalid")
        check(not any(tag in ("iframe","embed","object") and "report.pdf" in str(a) or tag=="link" and "report.pdf" in str(a) and a.get("rel") in ("prefetch","preload") for tag,a in page.tags),"PDF autoload present")
        artwork_expected = {"cover.jpg":"5942d2dbbdd62398f65686b89bf42b0faa993ef08a0ccf3fb7196aedb33a5a0c","social.jpg":"d6302892cdeca9e0180b033dc00d5bebc8396806cf2abd8b518a9118e19986b5"} if slug=="reimagining-job-roles-and-families" else json.loads((ROOT/"docs/industry-report-release-manifest.json").read_text())[slug]["artwork"]
        for filename,digest in artwork_expected.items():
            artwork=p.parent/filename
            check(artwork.is_file() and hashlib.sha256(artwork.read_bytes()).hexdigest()==digest,"Approved web artwork missing or changed: "+filename,blockers)
        display_name="portfolio-cover.jpg" if (p.parent/"portfolio-cover.jpg").is_file() else "cover.jpg"
        check(any(a.get("src")==route+display_name and a.get("alt") for a in page.elements("img")),"Approved website portfolio cover not used")
        if slug=="banking-financial-intermediation-age-of-ai":
            from PIL import Image
            with Image.open(p.parent/"cover.jpg") as im:
                w,h=im.size
            check(meta.get("citation_publication_date")=="2026/12/10" and meta.get("article:published_time")=="2026-12-10","Banking citation and social dates")
            check(meta.get("og:image")==canonical+"cover.jpg" and meta.get("og:image:width")==str(w) and meta.get("og:image:height")==str(h),"Banking social cover identity/dimensions")
            check(any(a.get("src")==route+"portfolio-cover.jpg" and a.get("width")=="680" and a.get("height")=="896" for a in page.elements("img")),"Banking cover dimensions")
            check(any(a.get("href")=="https://orcid.org/0009-0006-1638-9614" for a in page.elements("a")),"Banking ORCID missing")
            check(any(a.get("href")=="https://creativecommons.org/licenses/by/4.0/" and a.get("rel")=="license" for a in page.elements("a")),"Banking scoped licence missing")
            raw=p.read_text()
            check(raw.count('class="publication-finding"')==5 and "54 references" in raw,"Banking findings/reference count")
            check("third-party" in raw.lower() and "separately controlled data" in raw and "statutory exceptions" in raw,"Banking scoped rights notice")
            check("AI assistance was used in research support" in raw,"Banking AI-assistance disclosure")
            check('datetime="2026-12-10">December 2026</time>' in raw and "Epistamate Research. 10 December 2026." in raw,"Banking visible date/citation")
            check("citation_doi" not in meta,"Unexpected Banking DOI")
        if slug=="power-sector-ai-changing-economics-electricity":
            from PIL import Image
            for name, size in (("cover.jpg",(679,960)),("social.jpg",(1200,630))):
                with Image.open(p.parent/name) as im: check(im.size==size,"Power Sector artwork dimensions: "+name)
            check(any(a.get("src")==route+"portfolio-cover.jpg" and a.get("width")=="680" and a.get("height")=="896" for a in page.elements("img")),"Power Sector cover dimensions")
            check(meta.get("citation_publication_date")=="2026/12/09","Power Sector citation date")
            check(any(a.get("href")=="https://orcid.org/0009-0006-1638-9614" for a in page.elements("a")),"Power Sector ORCID missing")
            check(any(a.get("href")=="https://creativecommons.org/licenses/by/4.0/" and a.get("rel")=="license" for a in page.elements("a")),"Power Sector scoped licence missing")
        if slug=="oil-and-gas-engineering-innovation-and-ai":
            from PIL import Image
            with Image.open(p.parent/"cover.jpg") as cover:
                check(cover.size==(680,896),"Oil and Gas cover dimensions differ from portfolio")
            check(any(a.get("src")==route+"portfolio-cover.jpg" and a.get("width")=="680" and a.get("height")=="896" for a in page.elements("img")),"Oil and Gas cover HTML dimensions differ from portfolio")
for p in (ROOT/"insights").rglob("*.html"):
    page=Page(p)
    for tag,a in page.tags:
        for attr in ("href","src","poster"):
            v=a.get(attr)
            if not v or v.startswith(("#","mailto:","data:","javascript:","//")): continue
            u=urlsplit(v); target=page.local(v)
            if target is None: continue
            check(not u.path.startswith("/blog"),f"{p.relative_to(ROOT)}: obsolete URL {v}")
            check(target.is_file() or u.path.startswith("/api/"),f"{p.relative_to(ROOT)}: missing local target {v}")
# Validate local fragment links on the eight presentation-review pages.
review_pages=[file_for(r) for r in ("/","/insights/","/insights/articles/",BASE)]+[file_for(BASE+s+"/") for s in SLUGS]
anchor_count=0
for p in review_pages:
    page=Page(p)
    for a in page.elements("a"):
        v=a.get("href","");u=urlsplit(v)
        if not u.fragment: continue
        target=page.local(v)
        if target is None or target not in review_pages: continue
        anchor_count+=1
        check(unquote(u.fragment) in Page(target).ids,f"{p.relative_to(ROOT)}: missing fragment {v}")
for r in ("/insights/","/insights/articles/",BASE):
    pg=Page(file_for(r))
    if r=="/insights/":
        links={a.get("href") for a in pg.elements("a") if "hub-destination" in a.get("class","").split()}
        check(any(a.get("aria-label")=="Insights sections" for a in pg.elements("nav")) and links=={"/insights/research/","/insights/articles/"},"Overview collection navigation missing")
    else:
        check(any(a.get("aria-label")=="Insights sections" for a in pg.elements("nav")),"Secondary navigation missing: "+r)
# Public edition identity and author-supplied verbatim abstract (standard v1.2).
fixture=json.loads((ROOT/"docs/governed-research-state-v2-publication-source.json").read_text())
grs=file_for(BASE+"governed-research-state/").read_text()
def graph(html):
    return json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html,re.S).group(1))["@graph"]
def text_content(html):
    return unescape(re.sub(r"<[^>]+>","",html)).strip()
sec=re.search(r'<section class="publication-abstract"[^>]*>(.*?)</section>',grs,re.S).group(1)
paragraphs=[text_content(x) for x in re.findall(r"<p>(.*?)</p>",sec,re.S)]
check("\n\n".join(paragraphs)==fixture["abstract"],"V2 abstract differs from author-original supplied text")
check(text_content(re.search(r"<h1>(.*?)</h1>",grs,re.S).group(1))==fixture["title"],"V2 main title not separate")
check(f'<p class="publication-subtitle">{fixture["subtitle"]}</p>' in grs,"V2 subtitle missing")
for file in (file_for(BASE+"governed-research-state/"),file_for(BASE)):
    nodes=[n for n in graph(file.read_text()) if n.get("identifier")==fixture["doi"]]
    check(len(nodes)==1 and nodes[0].get("abstract")==fixture["abstract"] and nodes[0].get("version")=="2.0" and nodes[0].get("datePublished")==fixture["date"],"V2 structured metadata mismatch: "+str(file))
check("https://doi.org/"+fixture["prior_doi"] in grs,"Earlier V2 version DOI missing")
job=file_for(BASE+"reimagining-job-roles-and-families/")
report=next(n for n in graph(job.read_text()) if n.get("@type")=="Report")
check(report.get("version")=="1.0" and report.get("datePublished")=="2026-12-01","First public edition metadata mismatch")
for p in (file_for("/insights/"),file_for(BASE),job):
    check(not re.search(r'(?i)\b(?:assured candidate|final candidate|public v[23]|version 3|edition 3|draft v[0-9])\b',p.read_text()),"Internal manuscript identity leaked: "+str(p))
# The artwork-only replacement PDF is checked byte-for-byte above; original text and non-cover pixels are preserved in the release archive.
import fitz
with fitz.open(pdf) as d:
    check(d.metadata.get("title")=="Reimagining job roles and families in the AI age","PDF title mismatch")
    check(not re.search(r'(?i)\b(?:candidate|draft|version 3|edition 3|v3)\b',d[0].get_text()),"Internal edition label on PDF cover")

catalog_text=file_for(BASE).read_text()
check("<h1>Epistamate Research</h1>" in catalog_text,"Research catalogue heading mismatch")
check(catalog_text.count("research-editorial-card")==3,"Expected three technical editorial introductions")
check(not re.search(r'<p class="publication-meta doi">',catalog_text),"Bibliography metadata leaked into catalogue cards")
commissioned_links=[a.get("href","") for a in catalog.elements("a") if a.get("href","")=="/commissioned-research.html"]
check("commissioned-research" in catalog.ids and bool(commissioned_links),"Commissioned research section or contact route missing")
check({a.get("data-industry") for a in catalog.elements("article") if a.get("data-industry")}==set(),"Forthcoming industry cards mismatch")
check(catalog_text.count('<p class="publication-kicker">Coming soon</p>')==0,"Forthcoming labels mismatch")
check(catalog.meta.get("og:image")=="https://epistamate.com/insights/research/social.jpg","Research sharing image missing")
check((ROOT/"insights/research/social.jpg").is_file() and (ROOT/"insights/research/portfolio-motif.svg").is_file(),"Portfolio artwork missing")
from PIL import Image
with Image.open(ROOT/"insights/research/social.jpg") as im: check(im.size==(1200,630),"Research sharing image dimensions")
check("research-report-grid" in catalog_text and catalog_text.count('class="publication-feature')==len(latest_reports),"Published report grid mismatch")
from urllib.parse import parse_qs, quote
research_paths=[p["discovery_url"] for p in latest_reports]
actual_latest=[a.get("href") for a in catalog.elements("a") if a.get("class")=="publication-cover-link"]
check(actual_latest==research_paths,"Latest research order or coverage mismatch")
expected_industries={i:sum(i in p["industries"] for p in research_reports) for i in sorted({i for p in research_reports for i in p["industries"]})}
industry_links=[a for a in catalog.elements("a") if a.get("class")=="research-discovery-link"]
industry_queries=[parse_qs(urlsplit(a.get("href","")).query) for a in industry_links]
check(all(q.get("type")==["institutional_report"] for q in industry_queries),"Industry links must lead to institutional reports")
check({q["industry"][0] for q in industry_queries if "industry" in q}==set(expected_industries),"Institutional sector coverage")
check(sum(q.get("scope")==["enterprise"] for q in industry_queries)==int(any(not p["industries"] for p in research_reports)),"Enterprise research route coverage")
check("Latest research reports" in catalog_text and "Explore our research" in catalog_text,"Two research paths absent")
collection=Page(file_for("/insights/publications/"))
for report in research_reports:
    cover=next((a for a in report["editions"][0]["artifacts"] if a["standing"]=="current" and a.get("role","report")=="report"),None)
    if not cover: continue
    cover_path=(ROOT/cover["path"]).parent/"cover.jpg"
    display=cover_path.with_name("portfolio-cover.jpg")
    record=json.loads((ROOT/cover["manifest"]).read_text())[cover["key"]]
    if display.exists() and "portfolio-cover.jpg" in record.get("artwork",{}):
        check(hashlib.sha256(display.read_bytes()).hexdigest()==record["artwork"]["portfolio-cover.jpg"],"Approved original portfolio identity "+report["id"])
        cover_path=display
    elif display.exists():
        display_manifest=json.loads((ROOT/"docs/portfolio-display-artwork.json").read_text())
        rel=display.relative_to(ROOT).as_posix()
        record=display_manifest[rel]
        check(hashlib.sha256(display.read_bytes()).hexdigest()==record["sha256"],"Portfolio artwork identity "+report["id"])
        check(hashlib.sha256(cover_path.read_bytes()).hexdigest()==record["approved_cover_sha256"],"Original approved cover preserved "+report["id"])
        check(hashlib.sha256((ROOT/record["source_path"]).read_bytes()).hexdigest()==record["source_sha256"] and report["website_presentation"]["artwork"]==rel and report["website_presentation"]["publication_month"]==report["date"][:7],"Portfolio artwork source identity "+report["id"])
        cover_path=display
    from PIL import Image
    with Image.open(cover_path) as im: width,height=im.size
    if display.exists(): check((width,height)==(680,896),"Portfolio artwork format "+report["id"])
    cover_url="/"+cover_path.relative_to(ROOT).as_posix()
    for page,label in [(collection,"catalogue")]+([(catalog,"landing")] if report in latest_reports else []):
        imgs=[i for i in page.elements("img") if i.get("src")==cover_url]
        check(len(imgs)==1 and imgs[0].get("width")==str(width) and imgs[0].get("height")==str(height),"Approved cover dimensions "+label+": "+report["id"])
about=Page(ROOT/"about.html")
for url in ("https://www.linkedin.com/in/abhishek-sinha-bgl","https://orcid.org/0009-0006-1638-9614","https://www.thinkers360.com/tl/profiles/view/33650"):
    check(sum(a.get("href")==url and a.get("rel")=="me" for a in about.elements("a"))==1,"Visible professional identity link: "+url)
check("research-perspective" in catalog.ids and "appropriate attribution" in catalog_text,"Research perspective or reuse orientation missing")
check("Free to read" not in catalog_text and "Available without charge" not in job.read_text(),"Transactional access labels remain")
check(catalog_text.count('class="research-industry-motif"')==0,"Forthcoming editorial motifs mismatch")
check(any(a.get("href")=="https://orcid.org/0009-0006-1638-9614" for a in Page(job).elements("a")),"Visible ORCID link missing")
check(any(a.get("href")=="https://creativecommons.org/licenses/by/4.0/" and a.get("rel")=="license" for a in Page(job).elements("a")),"Reuse notice or licence link missing")
check(BASE+"#commissioned-research" in {a.get("href") for a in Page(job).elements("a")},"Report-to-commissioned research route missing")
# Every public page using the standard primary navigation must expose Research.
for p in ROOT.rglob("*.html"):
    rel=p.relative_to(ROOT)
    if rel.parts[0] in ("preview","qa",".git"): continue
    raw=p.read_text()
    nav=re.search(r'<div class="nav-links">([\s\S]*?)</div>',raw)
    if nav:
        check(nav.group(1).count('href="/insights/research/"')==1,"Missing or duplicate Research navigation: "+str(rel))
        check(nav.group(1).count('href="/intellectual-network.html"')==1,"Missing or duplicate Network navigation: "+str(rel))
class ActionFragment(HTMLParser):
    """Parse actual anchor/button elements, rather than matching a URL in scripts."""
    def __init__(self,html):
        super().__init__();self.actions=[];self.current=None;self.feed(html)
    def handle_starttag(self,tag,attrs):
        if tag in ("a","button"):
            self.current=[tag,dict(attrs),""];self.actions.append(self.current)
    def handle_data(self,data):
        if self.current:self.current[2]+=data
    def handle_endtag(self,tag):
        if self.current and self.current[0]==tag:self.current=None

def named_action(actions,tag,text,destination=None,css_class=None):
    matches=[]
    for t,a,label in actions:
        if t!=tag or " ".join(label.split())!=text:continue
        if destination is not None and a.get("href")!=destination:continue
        if css_class and css_class not in a.get("class","").split():continue
        if a.get("target","_self")!="_self" or "disabled" in a or "hidden" in a or a.get("aria-disabled")=="true" or a.get("aria-hidden")=="true" or a.get("tabindex")=="-1":continue
        if a.get("aria-label",text)!=text:continue
        matches.append(a)
    return len(matches)==1

def home_research_action(raw):
    scopes=re.findall(r'<div\b[^>]*class="hz-actions"[^>]*>([\s\S]*?)</div>',raw)
    return len(scopes)==1 and named_action(ActionFragment(scopes[0]).actions,"a","Read our research →",BASE)

def explorer_navigation(raw,origin):
    headers=re.findall(r'<header\b[^>]*class="ep-nav(?: [^"]*)?"[^>]*>([\s\S]*?)</header>',raw)
    if len(headers)!=1:return False
    header=headers[0];actions=ActionFragment(header).actions
    if not named_action(actions,"a","Epistamate",BASE,"ep-wordmark"):return False
    if not named_action(actions,"a","Exit Explorer",origin,"ep-exit"):return False
    nav=re.findall(r'<nav\b[^>]*aria-label="Explorer navigation"[^>]*>([\s\S]*?)</nav>',header)
    if len(nav)!=1:return False
    buttons=ActionFragment(nav[0]).actions
    expected=["← Back","Overview","Questions","Trail","Summary","Research & evidence"]
    actual=[" ".join(label.split()) for tag,a,label in buttons if tag=="button"]
    if actual!=expected:return False
    # Back may be dynamically disabled at the opening, but all other
    # controls must be usable native buttons with the accepted labels.
    if not all(named_action(buttons,"button",label) for label in expected[1:]):return False
    return True

home_raw=(ROOT/"index.html").read_text()
check(home_research_action(home_raw),"Homepage research action missing or inaccessible")
# Fail-closed regression fixtures run with the release check.
check(not home_research_action(home_raw.replace('href="/insights/research/">Read our research','href="/about.html">Read our research')),"Homepage destination regression fixture failed")
check(not home_research_action(home_raw.replace('>Read our research →</a>','></a>')),"Homepage accessible-name regression fixture failed")

# Verify newly released PDF byte identities and metadata against the approved release manifest.
manifest=json.loads((ROOT/"docs/industry-report-release-manifest.json").read_text())
for slug,record in manifest.items():
    p=file_for(BASE+slug+"/")
    pdf=p.parent/"report.pdf"
    check(pdf.is_file() and hashlib.sha256(pdf.read_bytes()).hexdigest()==record["pdf_sha256"],"Release PDF identity mismatch: "+slug)
    if pdf.is_file():
        check(pdf.stat().st_size==record["pdf_bytes"],"Release PDF byte length mismatch: "+slug)
        with fitz.open(pdf) as doc:
            check(doc.metadata.get("title")==record["title"] and len(doc)==record["pages"],"Release PDF metadata mismatch: "+slug)
            release_date=record.get("date","2026-12-04")
            from datetime import date
            release_day=date.fromisoformat(release_date) if release_date else date.fromisoformat(record["edition_month"]+"-01")
            edition_month=record.get("edition_month")
            check(not edition_month or edition_month==(release_date[:7] if release_date else record["edition_month"]),"Edition month mismatch: "+slug)
            formatted=release_day.strftime("%B %Y") if edition_month else f"{release_day.day} {release_day:%B %Y}"
            cover_text=" ".join(doc[0].get_text().split())
            if slug=="ai-economics-dependable-reliance":
                # Approved raster-only cover: verify the manifested release PDF's embedded artwork identity and actual title-page month.
                expected_cover="a52f609c938eab1a32a7c3e67c07763f6229ffee0b349fee041bf93e2d39c1d1" # exact embedded image in the approved, separately fingerprinted PDF
                check(any(hashlib.sha256(doc.extract_image(i[0])["image"]).hexdigest()==expected_cover for i in doc[0].get_images(full=True)),"Approved raster cover identity: "+slug)
                cover_text+=" "+" ".join(doc[1].get_text().split())
            check(formatted in cover_text,"Release date mismatch: "+slug)
            check(not re.search(r'(?i)\b(?:author-review copy|prepared for author review|private candidate)\b',doc[0].get_text()),"Private wording on cover: "+slug)
            if slug=="banking-financial-intermediation-age-of-ai":
                check(doc.metadata.get("author")=="Abhishek Sinha","Banking PDF author")
                check(formatted in " ".join(doc[-1].get_text().split()),"Banking publication-information date")
                check("CC BY 4.0" in doc[-1].get_text(),"Banking PDF reuse notice")
                check("9 December 2026" not in " ".join(doc[0].get_text().split()) and "9 December 2026" not in " ".join(doc[-1].get_text().split()),"Superseded date in Banking publication information")
            if slug=="power-sector-ai-changing-economics-electricity":
                check(doc.metadata.get("author")=="Abhishek Sinha","Power Sector PDF author")
                check("CC BY 4.0" in doc[-1].get_text(),"Power Sector PDF reuse notice missing")
            if slug=="oil-and-gas-engineering-innovation-and-ai":
                check("CC BY 4.0" in doc[-1].get_text() and "No licence is granted" not in doc[-1].get_text(),"Public reuse notice missing or provisional")
                check("cannot be assessed solely through its deployment" in " ".join(doc[1].get_text().split()),"Approved AI perspective missing from PDF summary")
    n=next(x for x in graph(p.read_text()) if x.get("@type")=="Report")
    rp=registry_by_id[slug];expected_date=None if rp.get("pending_release")=="first_publication" else rp["date"]
    check(n.get("datePublished")==expected_date and n.get("version")==rp["editions"][0]["label"] and n.get("numberOfPages")==record["pages"],"Landing metadata mismatch: "+slug)
    if slug=="banking-financial-intermediation-age-of-ai":
        rp=registry_by_id[slug]
        check(rp["date"]==rp["editions"][0]["date"]==n["datePublished"]=="2026-12-10","Banking work, edition and structured dates")
        check(n.get("name")==rp["title"] and n.get("alternativeHeadline")==rp["subtitle"] and n.get("inLanguage")=="en-GB","Banking title, subtitle and language")
        check(n.get("publisher",{}).get("name")=="Epistamate Research" and n.get("license")=="https://creativecommons.org/licenses/by/4.0/" and "third-party" in n.get("copyrightNotice","").lower() and n.get("usageInfo")==rp["canonical_url"]+"#reuse","Banking imprint/rights metadata")
        check(n.get("encoding",{}).get("contentUrl")==rp["canonical_url"]+"report.pdf" and n.get("url")==rp["canonical_url"],"Banking canonical/PDF metadata")
        check(rp["industries"]==["Banking"] and rp["investigations"]==["banking-financial-intermediation"],"Banking discovery association")
        check(bool(actual_latest) and actual_latest[0]==latest_reports[0]["discovery_url"],"Latest research report must match registry chronology")
        check(rp["canonical_url"] in urls,"Banking sitemap membership")

# Public navigation and canonical consistency: distinct canonical pages only in sitemap.
footer_expected = [["/commissioned-research.html","Commissioned research"],["/possibilities.html","Possibilities"],["/workshop.html","Workshop"],["/strategy.html","Strategy"],["/epistamate_demo.html","Research Workspace"],["/advisory.html","Advisory"],["/assurance.html","Assurance"],["/engine.html","How it works"],["/insights/research/","Research"],["/insights/","Insights"],["/about.html","About"],["/intellectual-network.html","Our intellectual network"],["/commissioned-research.html#enquiry","Get in touch"]]
pdf_urls={SITE+"/"+path for work in research_reports for edition in work["editions"] for a in edition.get("artifacts",[]) if a["standing"] in ("current","archived") for path in [a["path"]]+([a["versioned_path"]] if a.get("versioned_path") else [])}
actual_pdf_urls={u for u in urls if urlsplit(u).path.endswith(".pdf")}
check(actual_pdf_urls==pdf_urls,"Institutional PDF sitemap membership differs from current registry")
footer_pages = set(file_for(urlsplit(u).path) for u in urls if u not in actual_pdf_urls) | {ROOT/"scholarly-source-check.html", ROOT/"contact-success.html", ROOT/"insights/articles/when-ai-changes-world-around-enterprise.html"}
for u in urls:
    p=file_for(urlsplit(u).path)
    if not p.is_file() or u in actual_pdf_urls: continue
    page=Page(p)
    check(page.canonical==[u],"Sitemap canonical mismatch: "+u)
    check("noindex" not in page.meta.get("robots","").lower() or any(w.get("pending_release") and w["canonical_url"]==u for w in registry),"Non-indexable sitemap entry: "+u)
# Standalone experiences are individually approved by the public boundary.
explorer_pages={ROOT/e["path"] for e in json.loads((ROOT/"data/public-boundary.json").read_text())["research_explorers"]}
check(explorer_pages<=footer_pages,"Approved Explorer missing from sitemap verification")
for p in sorted(footer_pages):
    if not p.is_file(): continue
    raw=p.read_text()
    if p in explorer_pages:
        origin="/"+p.parent.relative_to(ROOT).as_posix()+"/"
        check(explorer_navigation(raw,origin),"Explorer institutional navigation inconsistent: "+str(p.relative_to(ROOT)))
        for bad in (raw.replace('class="ep-wordmark" href="/insights/research/"','class="ep-wordmark" href="/about.html"'),
                    raw.replace('class="ep-exit" href="'+origin+'"','class="ep-exit" href="/insights/research/"'),
                    raw.replace('>Research &amp; evidence</button>','>Unavailable</button>'),
                    raw.replace('>Questions</button>','>Unavailable</button>')):
            check(bad!=raw and not explorer_navigation(bad,origin),"Explorer navigation regression fixture failed: "+str(p.relative_to(ROOT)))
    else:
        match=re.search(r'<div class="footer-links">([\s\S]*?)</div>',raw)
        actual=[list(x) for x in re.findall(r'<a href="([^"]+)">([^<]+)</a>',match.group(1))] if match else []
        check(actual==footer_expected,"Footer links inconsistent: "+str(p.relative_to(ROOT)))
    for a in Page(p).elements("a"):
        v=a.get("href","")
        if not v: continue
        u=urlsplit(v)
        if u.netloc and u.netloc!="epistamate.com": continue
        if u.scheme and u.scheme not in ("http","https"): continue
        target=Page(p).local(v)
        if target is None: continue
        if target==ROOT/"index.html":
            check(u.fragment!="contact","Obsolete homepage contact anchor: "+str(p.relative_to(ROOT)))
        if u.path.startswith("/blog/") or u.path=="blog/index.html":
            check(False,"Obsolete internal navigation: "+str(p.relative_to(ROOT))+" "+v)
# Article archive completeness and primary navigation.
article_root=ROOT/"insights/articles"
archive=Page(article_root/"archive.html")
article_files={p for p in article_root.rglob("*.html") if p.name not in ("index.html","archive.html")}
archive_cards=[a.get("href") for a in archive.elements("a") if "article-card" in a.get("class","").split()]
expected_cards={p.get("local_aliases",[p["discovery_url"]])[0] for p in registry if p["type"] in ("article","essay")}
expected_local={"/"+p.relative_to(ROOT).as_posix() for p in article_files}
check(expected_local<=expected_cards,"Missing local archive record")
check(set(archive_cards)==expected_cards and len(archive_cards)==len(expected_cards),"Article archive coverage or duplicate entries")
check(f"Explore all {len(expected_cards)} articles and individual essays" in (article_root/"archive.html").read_text(),"Archive count mismatch")
nav_expected=["/commissioned-research.html","/possibilities.html","/#applications","/engine.html","/insights/research/","/insights/","/intellectual-network.html","/about.html"]
for p in article_root.rglob("*.html"):
    raw=p.read_text()
    match=re.search(r'<(?:div|nav)\b[^>]*class="nav-links"[^>]*>([\s\S]*?)</(?:div|nav)>',raw)
    actual=re.findall(r'href="([^"]+)"',match.group(1)) if match else []
    check(actual==nav_expected,"Article primary navigation mismatch: "+str(p.relative_to(ROOT)))
recent=re.search(r'<section[^>]*id="industry-research"[^>]*>([\s\S]*?)</section>',(ROOT/"insights/index.html").read_text())
recent_expected=sorted(sorted(registry,key=lambda p:p["title"]),key=lambda p:(p["date"][:7],p.get("pending_release")=="first_publication",p["date"]),reverse=True)[:editorial["insights_recent_limit"]]
check(bool(recent and all(p["discovery_url"] in recent.group(1) for p in recent_expected)),"Missing recent publication selection")
check(bool(recent and len(re.findall(r'class="hub-record"',recent.group(1)))==len(recent_expected)),"Recent selection exceeds bound")
check(bool(recent and re.findall(r'<h3><a href="([^"]+)">',recent.group(1))==[p["discovery_url"] for p in recent_expected]),"Recent selection not chronological")
check('action="/insights/publications/" method="get"' in (ROOT/"insights/index.html").read_text(),"Overview search missing")
# Historical and cross-published pages are deliberately outside the sitemap.
check("https://epistamate.com/insights/articles/when-ai-changes-world-around-enterprise.html" not in urls,"Cross-canonical essay should not be in sitemap")

import subprocess
result=subprocess.run(["node",str(ROOT/"scripts/generate_publications.mjs"),"--check"],cwd=ROOT)
check(result.returncode==0,"Publication registry/catalogue verification failed")
result=subprocess.run(["node",str(ROOT/"scripts/generate_discovery_destinations.mjs"),"--check"],cwd=ROOT)
check(result.returncode==0,"Registry destination verification failed")
print(json.dumps({"legacy_redirects":len(old),"sitemap_urls":len(urls),"detail_pages":len(SLUGS),"anchor_checks":anchor_count,"errors":sorted(set(errors)),"release_blockers":sorted(set(blockers)),"release_ready":not errors and not blockers},indent=2))
sys.exit(1 if errors or (blockers and "--preview" not in sys.argv) else 0)
