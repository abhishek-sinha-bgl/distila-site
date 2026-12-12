"""Experimental public projection. Standard library only; no models, network or private sources."""
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qs
from html import unescape
import argparse, copy, hashlib, json, re, xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
ORIGIN="https://epistamate.com"
PREFIX="/insights/public-information/v1/"
BASELINE="2026-12-12"
READ=lambda p:(ROOT/p).read_text(encoding="utf-8")
J=lambda p:json.loads(READ(p))
sha=lambda b:hashlib.sha256(b).hexdigest()
plain=lambda s:re.sub(r"\s+"," ",unescape(re.sub(r"<[^>]+>"," ",s))).strip()
SCRIPT=re.compile(r'<script type="application/ld\+json">([\s\S]*?)</script>')
def graph(html):
    m=SCRIPT.search(html)
    if not m:return []
    v=json.loads(m[1]);return v.get("@graph",[v])
def write_graph(html,nodes):
    # One existing JSON-LD graph per page; preserve all human-facing markup.
    value={"@context":"https://schema.org","@graph":[{k:v for k,v in n.items() if k!="@context"} for n in nodes]}
    tag='<script type="application/ld+json">'+json.dumps(value,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")+"</script>"
    return SCRIPT.sub(lambda _:tag,html,count=1) if SCRIPT.search(html) else html.replace("</head>",tag+"</head>",1)
def paragraphs(html):
    return [plain(m) for m in re.findall(r"<p\b[^>]*>([\s\S]*?)</p>",html)]
def paragraph(html,needle):
    hits=[x for x in paragraphs(html) if needle in x]
    if not hits:raise ValueError("missing approved paragraph: "+needle)
    return hits[0]
def citation(html):
    m=re.search(r"<dt>Suggested citation</dt>\s*<dd>([\s\S]*?)</dd>",html)
    if m:return plain(m[1])
    return next((p.removeprefix("Suggested citation:").strip() for p in paragraphs(html) if p.startswith("Suggested citation:")),None)
def rights(html):
    p=next((x for x in paragraphs(html) if x.startswith("Reuse:")),None)
    if not p:return None
    m=re.search(r'<a\b[^>]*rel="license"[^>]*href="([^"]+)"',html)
    if not m:m=re.search(r'<a\b[^>]*href="([^"]+)"[^>]*rel="license"',html)
    if not m:raise ValueError("visible reuse without explicit licence link")
    return {"notice":p,"license_url":m[1]}
def entity_node(nodes,p):
    return next((n for n in nodes if n.get("@type") in ("Report","ScholarlyArticle","Article","BlogPosting") and (n.get("url")==p["canonical_url"] or n.get("@id","").split("#")[0]==p["canonical_url"])),None)
def date_precision(d):return "day" if d and len(d)==10 else "month" if d else None
def public_person(d,key):
    v=d["people"][key];return {"name":v["name"],**({"orcid":v["orcid"]} if v.get("orcid") else {})}
def public_record(d,p,html):
    nodes=graph(html); n=entity_node(nodes,p) or {}
    is_detail=p["type"] in ("institutional_report","technical_paper")
    if is_detail:
        assert n.get("name")==p["title"],p["id"]
        assert n.get("datePublished")==p["date"],p["id"]
    rec={k:copy.deepcopy(p[k]) for k in ("id","type","standing","title","summary","canonical_url","industries","themes","enterprises","investigations","series")}
    rec["publication_date"]=p["date"];rec["date_precision"]=date_precision(p["date"])
    rec["authors"]=[public_person(d,a) for a in p["authors"]]
    rec["publisher"]=n.get("publisher",{}).get("name",d["publishers"][p["publisher"]]["name"]) if isinstance(n.get("publisher",{}),dict) else d["publishers"][p["publisher"]]["name"]
    if p.get("subtitle"):rec["subtitle"]=p["subtitle"]
    rec["abstract"]=n.get("abstract") if is_detail else None
    rec["abstract_status"]="not_available_in_projection"
    if rec["abstract"]:
        section=re.search(r'<section\b[^>]*class="publication-abstract"[^>]*data-abstract-status="verified"[^>]*>([\s\S]*?)</section>',html)
        assert section,("unverified abstract",p["id"])
        visible=[plain(x) for x in re.findall(r"<p\b[^>]*>([\s\S]*?)</p>",section[1])]
        visible=[x for x in visible if x!="From the report's executive summary"]
        assert plain(" ".join(visible)).startswith(plain(rec["abstract"])),("abstract disagreement, review source",p["id"])
        rec["abstract"]="\n\n".join(visible)
        rec["abstract_status"]="approved_page_excerpt" if "From the report's executive summary" in section[1] else "approved_page_abstract"
    rec["citation"]=citation(html) if html else None
    rec["rights"]=rights(html) if is_detail else None
    rec["review_status"]=p.get("publication_status") or n.get("creativeWorkStatus")
    rec["material_qualifications"]=[]  # Only verbatim public scope/findings notes; absence is not absence of limitations.
    if is_detail:
        for section in re.findall(r'<section\b[^>]*>[\s\S]*?</section>',html):
            heading=re.search(r"<h2\b[^>]*>([\s\S]*?)</h2>",section)
            if heading and re.search(r"scope|limitations|read the full analysis|what this.*establish",plain(heading[1]),re.I):
                for para in paragraphs(section):
                    if para!="Research scope" and not re.search(r"^(Suggested citation:|Reuse:|Read or download|AI assistance|Research and editorial)",para):rec["material_qualifications"].append(para)
        rec["material_qualifications"]=list(dict.fromkeys(rec["material_qualifications"]))
    rec["editions"]=[]
    for e in p.get("editions",[]):
        edition={k:e[k] for k in ("id","label","date","doi","external_url") if k in e}
        edition["date_precision"]=date_precision(e.get("date"))
        edition["artifacts"]=[]
        for a in e.get("artifacts",[]):
            art={"id":a["id"],"standing":a["standing"]}
            if a["standing"]=="current":
                manifest=J(a["manifest"])[a["key"]];b=(ROOT/a["path"]).read_bytes()
                assert sha(b)==manifest["pdf_sha256"],a["id"]
                art.update(url=urljoin(ORIGIN,"/"+a["path"]),sha256=sha(b),bytes=len(b),media_type="application/pdf",pages=manifest["pages"])
            edition["artifacts"].append(art)
        rec["editions"].append(edition)
    if rec["editions"]:rec["current_edition_id"]=rec["editions"][0]["id"]
    rec["availability"]={"abstract":rec["abstract_status"],"citation":"publisher_supplied" if rec["citation"] else "not_available_in_projection","rights":"scoped_public_notice" if rec["rights"] else "not_available_in_projection","review_status":"explicitly_reported" if rec["review_status"] else "not_reported_in_projection","edition":"represented" if rec["editions"] else "not_reported_in_projection","qualifications":"approved_scope_extracts" if rec["material_qualifications"] else "not_separately_extracted_check_abstract_and_full_work","doi":"represented" if any(e.get("doi") for e in rec["editions"]) else "not_reported_in_projection","relationships":"recorded_relationships_only_not_exhaustive"}
    rec["provenance"]={"identity_and_associations":"publication_registry","summary":"approved_catalogue_description","abstract":p["canonical_url"]+"#abstract-title" if rec["abstract"] else None,"citation":p["canonical_url"] if rec["citation"] else None,"rights":p["canonical_url"] if rec["rights"] else None,"qualifications":p["canonical_url"] if rec["material_qualifications"] else None,"artifact_identity":"approved_public_release_bytes_verified_against_release_record" if any(e["artifacts"] for e in rec["editions"]) else "not_reported_in_projection"}
    rec["availability"]["artifact_identity"]="verified_local_rendition" if any(a.get("sha256") for e in rec["editions"] for a in e["artifacts"]) else "not_reported_in_projection"
    rec["availability"]["relationships"]="recorded_relationships_only_not_exhaustive" if any(p["id"] in (x["from"],x["to"]) for x in d["relationships"]) else "none_recorded_in_this_collection"
    rec["provenance"]["publisher"]=p["canonical_url"] if n.get("publisher") else "publication_registry"
    rec["provenance"]["review_status"]="publication_registry_or_authoritative_page" if rec["review_status"] else None
    rec["provenance"]["edition_identity"]="publication_registry"
    if p["type"]=="institutional_report":
        folder=(ROOT/p["source"]["path"]).parent
        cover=folder/"portfolio-cover.jpg"
        if not cover.exists():cover=folder/"cover.jpg"
        rec["presentation"]={"cover_url":urljoin(ORIGIN,"/"+cover.relative_to(ROOT).as_posix()),"cover_sha256":sha(cover.read_bytes())}
    return rec

def offerings(research,workshop,possibilities):
    src=ORIGIN+"/insights/research/#commissioned-research"
    section=research[research.index('id="commissioned-research"'):research.index("</section>",research.index('id="commissioned-research"'))]
    condition=paragraph(section,"Scope, deliverables, commercial terms")
    items=[]
    for slug,title in [("commissioned-research","Commissioned enterprise research"),("research-partnership","Enterprise research partnership")]:
        m=re.search(r"<h3>"+re.escape(title)+r"</h3>([\s\S]*?)</article>",section)
        assert m
        pp=paragraphs(m[1])
        items.append(dict(id=slug,name=title,status="offered_subject_to_agreement",description=pp[0],indicative_arrangements=pp[1],conditions=condition,source_url=src,enquiry_email="hello@epistamate.com",enquiry_subject="Commissioned enterprise research"))
    items.append(dict(id="workshop",name="Organisational Intelligence Workshop",status="pilot_enquire",description=paragraph(workshop,"five-day, facilitator-led workshop"),indicative_arrangements=paragraph(workshop,"Group and individual learning reports"),conditions="Enquire to confirm availability and arrangements; no booking or price commitment.",source_url=ORIGIN+"/workshop.html",enquiry_email="hello@epistamate.com",enquiry_subject="Organisational Intelligence Workshop"))
    items.append(dict(id="reasoning-view",name="Reasoning View",status="evolving_approach_enquire",description=paragraph(possibilities,"What if your next report carried its reasoning"),indicative_arrangements=paragraph(possibilities,"One useful companion."),conditions="An exploratory professional conversation, not an available automated document processing service.",source_url=ORIGIN+"/possibilities.html",enquiry_email="hello@epistamate.com",enquiry_subject="Exploring a Reasoning View"))
    for slug,title,page,status,needle,second,subject in [
        ("advisory","Advisory applications","advisory.html","exploratory_application_enquire","A client needs more than a polished recommendation","Illustrative advisory scenario","Discuss an advisory application"),
        ("assurance","Assurance applications","assurance.html","exploratory_application_enquire","AI analysis can be persuasive","An inspectable trail supports accountable review","Discuss a possibility"),
        ("research-workspace","Governed Research Workspace","epistamate_demo.html","working_local_first_single_user_early_access","The governed Research Workspace is a local-first","The current workspace is a concrete implementation","Research Workspace enquiry"),
        ("decision-continuity","Strategy and Decision Continuity","strategy.html","evolving_approach_enquire","Epistamate is being designed","Illustrative scenario showing the intended professional experience","Exploring decision continuity"),
        ("workflow-assurance","GenAI workflow assurance","genai-control-evidence-review.html","exploratory_application_enquire","An AI workflow can satisfy","Actual assurance conclusions require evidence","Discuss a workflow review")]:
        h=READ(page)
        items.append(dict(id=slug,name=title,status=status,description=paragraph(h,needle),indicative_arrangements=paragraph(h,second),conditions="Enquire about suitability and availability. No general-purpose hosted service, commercial terms or automated intake is established.",source_url=ORIGIN+"/"+page,enquiry_email="hello@epistamate.com",enquiry_subject=subject))
    ctas={"commissioned-research":"Contact us about commissioned research","research-partnership":"Contact us about commissioned research","workshop":"Discuss your organisational question","reasoning-view":"Have a report in mind?","advisory":"Discuss an advisory application","assurance":"Discuss a possibility","research-workspace":"Discuss the Research Workspace","decision-continuity":"Explore a decision with us","workflow-assurance":"Discuss a workflow review"}
    for o in items:
        route=o["source_url"].split("#")[0].removeprefix(ORIGIN+"/")
        h=READ(route+"index.html" if route.endswith("/") else route)
        links=[unescape(m[0]) for m in re.findall(r'<a\b[^>]*href="(mailto:[^"]+)"[^>]*>([\s\S]*?)</a>',h) if ctas[o["id"]] in plain(m[1])]
        assert len(links)==1,("enquiry route",o["id"])
        u=urlsplit(links[0])
        o["enquiry_url"]=links[0]
        o["enquiry_email"]=u.path
        o["enquiry_subject"]=parse_qs(u.query).get("subject",[None])[0]
        o["status_basis"]="Interpretation of authoritative public page and existing pilot/early-access descriptions; confirm current availability by enquiry."
        o["availability"]="confirm_by_enquiry"
        o["provenance"]={"description":o["source_url"],"indicative_arrangements":o["source_url"],"status":"source_grounded_interpretation_not_verified_scheduling", "enquiry_url":o["source_url"]}
    return items

def compare(old,new):
    """Comparison of observed snapshots, not reconstruction of unknown historic releases."""
    o={p["id"]:p for p in old["publications"]};n={p["id"]:p for p in new["publications"]};out=[]
    for id,p in n.items():
        q=o.get(id)
        if not q:out.append((id,"new_publication"));continue
        if p.get("current_edition_id")!=q.get("current_edition_id"):
            out.append((id,"edition_changed_review_substance"))
        elif p["editions"]!=q["editions"]:out.append((id,"artifact_or_edition_metadata_changed_review_reason"))
        if p.get("presentation")!=q.get("presentation"):out.append((id,"presentation_changed"))
        excluded={"editions","current_edition_id","presentation"}
        if {k:v for k,v in p.items() if k not in excluded}!={k:v for k,v in q.items() if k not in excluded}:
            out.append((id,"public_metadata_changed"))
    for id in o.keys()-n.keys():out.append((id,"no_longer_listed_review_standing"))
    if old["relationships"]!=new["relationships"]:out.append(("collection","relationships_changed"))
    return sorted(out)

def atom(snapshot,previous=None):
    # Baseline inventory notices explicitly not dated historical publication events.
    ns="http://www.w3.org/2005/Atom";ET.register_namespace("",ns)
    f=ET.Element("{"+ns+"}feed")
    def put(parent,key,value,**attrs):
        e=ET.SubElement(parent,"{"+ns+"}"+key,attrs);e.text=value;return e
    observed=snapshot["observed_on"]+"T00:00:00Z"
    put(f,"id",ORIGIN+PREFIX+"updates.atom");put(f,"title","Epistamate published research: observed changes")
    put(f,"updated",observed);put(f,"subtitle","Snapshot observation date, day precision; not exact publication time. Baseline entries are inventory, not newly published events.")
    put(f,"link",None,rel="self",href=ORIGIN+PREFIX+"updates.atom")
    put(f,"link",None,rel="alternate",href=ORIGIN+"/insights/research/")
    author=put(f,"author",None);put(author,"name","Epistamate Research")
    by={x["id"]:x for x in snapshot["publications"]}
    events=compare(previous,snapshot) if previous else [(id,"baseline_inventory") for id in by]
    for id,kind in events:
        p=by.get(id);e=put(f,"entry",None)
        key=sha(json.dumps([id,kind,p or None,snapshot["observed_on"]],sort_keys=True).encode())[:24]
        put(e,"id",ORIGIN+PREFIX+"updates.atom#"+key)
        put(e,"title",kind.replace("_"," ")+": "+(p["title"] if p else id))
        put(e,"updated",observed);put(e,"category",None,term=kind)
        put(e,"link",None,rel="alternate",href=p["canonical_url"] if p else ORIGIN+"/insights/publications/")
        put(e,"summary",("Registered publication date: "+p["publication_date"]+". "+p["summary"]) if p else "Check authoritative collection and standing.")
    return ET.tostring(f,encoding="unicode",xml_declaration=True)+"\n"

def build():
    d=J("data/publications.json")
    files={};records=[]
    for p in sorted(d["publications"],key=lambda x:x["id"]):
        if p["standing"]!="published":continue
        html=READ(p["source"]["path"]) if not p["source"].get("repository") else ""
        r=public_record(d,p,html);records.append(r)
        if p["type"] not in ("institutional_report","technical_paper"):continue
        nodes=graph(html);n=entity_node(nodes,p)
        if r["abstract"]:n["abstract"]=r["abstract"]
        if r["rights"]:
            n["license"]=r["rights"]["license_url"]
            # Scoped notice remains accessible in full in the authoritative page and projection.
            if "copyrightNotice" not in n:n["copyrightNotice"]=r["rights"]["notice"]
        if r["review_status"]:n["creativeWorkStatus"]=r["review_status"]
        # Link explicit relationship targets via WebPage.relatedLink, not citation/corroboration.
        peers=[next(x["canonical_url"] for x in d["publications"] if x["id"]==(rel["to"] if rel["from"]==p["id"] else rel["from"])) for rel in d["relationships"] if p["id"] in (rel["from"],rel["to"])]
        pid=p["canonical_url"]+"#page"
        nodes=[x for x in nodes if x.get("@id")!=pid]
        nodes.append({"@type":"WebPage","@id":pid,"url":p["canonical_url"],"mainEntity":{"@id":n["@id"]},**({"relatedLink":peers} if peers else {})})
        files[p["source"]["path"]]=write_graph(html,nodes)
    research=READ("insights/research/index.html");workshop=READ("workshop.html");poss=READ("possibilities.html")
    offers=offerings(research,workshop,poss)
    nodes=graph(research);coll=next(n for n in nodes if n["@type"]=="CollectionPage")
    coll["hasPart"]=[{"@id":r["canonical_url"]+("#report" if r["type"]=="institutional_report" else "#publication")} for r in records if r["type"] in ("institutional_report","technical_paper")]
    nodes=[n for n in nodes if n.get("@type") not in ("Report","ScholarlyArticle")]
    # Preserve existing embedded technical bibliographic metadata, now generated
    # directly from the canonical corrected detail pages rather than a second inventory.
    for p in d["publications"]:
        if p["standing"]=="published" and p["type"]=="technical_paper":
            nodes.append(entity_node(graph(files[p["source"]["path"]]),p))
    for path,html,ns in [("insights/research/index.html",research,nodes),("workshop.html",workshop,graph(workshop)),("possibilities.html",poss,graph(poss)),*[(x,READ(x),graph(READ(x))) for x in ("advisory.html","assurance.html","epistamate_demo.html","strategy.html","genai-control-evidence-review.html")]]:
        here=[o for o in offers if o["source_url"].split("#")[0]==ORIGIN+("/insights/research/" if path.startswith("insights") else "/"+path)]
        ids={o["source_url"].split("#")[0]+"#offering-"+o["id"] for o in here}
        ns=[n for n in ns if n.get("@id") not in ids]
        for o in here:
            # Describe an evolving concept as WebPage, not an offered transactional Service.
            ns.append({"@type":"SoftwareApplication" if o["id"]=="research-workspace" else "Service" if o["status"]=="offered_subject_to_agreement" else "WebPage","@id":o["source_url"].split("#")[0]+"#offering-"+o["id"],"name":o["name"],"url":o["source_url"],"description":" ".join([o["description"],o["indicative_arrangements"],o["conditions"]]),**({"provider":{"@id":ORIGIN+"/#organization"}} if o["status"]=="offered_subject_to_agreement" else {})})
        files[path]=write_graph(html,ns)
    home=READ("index.html");hn=graph(home)
    for n in hn:
        if n.get("@type")=="Service" and n.get("url") in (ORIGIN+"/advisory.html",ORIGIN+"/genai-control-evidence-review.html"):
            n["@type"]="WebPage";n.pop("provider",None)
    files["index.html"]=write_graph(home,hn)
    ids={r["id"] for r in records}
    inv={x for r in records for x in r["investigations"]};ser={x for r in records for x in r["series"]}
    snapshot={"schema_version":"1.0","observed_on":BASELINE,"scope":d["scope"],"publications":records,"investigations":[{"id":x["id"],"label":x["label"]} for x in d["investigations"] if x["id"] in inv],"series":[{"id":x["id"],"label":x["label"]} for x in d["series"] if x["id"] in ser],"relationships":[{k:r[k] for k in ("from","to","type","reason") if k in r} for r in d["relationships"] if r["from"] in ids and r["to"] in ids]}
    return files,snapshot,offers

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");a=parser.parse_args()
    policy=J("data/public-boundary.json")
    files,snapshot,offers=build()
    snapshot.pop("observed_on",None)
    snapshot["snapshot_sha256"]=sha(json.dumps(snapshot,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode())
    folder=PREFIX.lstrip("/")
    if policy["public_information"]:
        schema=J("data/public-information-schema.json")
        files[folder+"schema.json"]=json.dumps(schema,ensure_ascii=False,indent=2)+"\n"
        files[folder+"publications.json"]=json.dumps(snapshot,ensure_ascii=False,indent=2)+"\n"
        files[folder+"offerings.json"]=json.dumps({"schema_version":"1.0","offerings":offers},ensure_ascii=False,indent=2)+"\n"
        files[folder+"index.json"]=json.dumps({"schema_version":"1.0","scope":snapshot["scope"],"publications":ORIGIN+PREFIX+"publications.json","offerings":ORIGIN+PREFIX+"offerings.json","schema":ORIGIN+PREFIX+"schema.json","snapshot_sha256":snapshot["snapshot_sha256"],"change_semantics":"Current snapshot only. Differences do not establish substantive change or correction; consult approved edition and release information."},indent=2)+"\n"
        for page in ("insights/research/index.html","index.html"):
            h=files.get(page,READ(page))
            link='<link rel="alternate" type="application/json" href="'+PREFIX+'index.json" title="Epistamate public information">'
            if link not in h:h=h.replace("</head>",link+"</head>",1)
            files[page]=h
        if policy["agent_navigation"]:
            files["llms.txt"]="# Epistamate\n\n> Independent evidence-led research and professional exploration. Authoritative editorial representations remain the linked pages.\n\n## Research\n- [Research](https://epistamate.com/insights/research/)\n- [Catalogue](https://epistamate.com/insights/publications/)\n- [Public information index](https://epistamate.com"+PREFIX+"index.json)\n- [Methodology](https://epistamate.com/engine.html)\n\n## Professional offerings\n- [Offering information](https://epistamate.com"+PREFIX+"offerings.json)\n- [About](https://epistamate.com/about.html)\n"
    for path,content in files.items():
        dest=ROOT/path
        if a.check:assert dest.read_text()==content,"stale "+path
        else:dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(content,encoding="utf-8")
    print("PASS" if a.check else "GENERATED",len(snapshot["publications"]),"works;",len(offers),"offering routes;",len(files),"outputs")
if __name__=="__main__":main()
