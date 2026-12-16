"""Real Chromium rendering against the checked-out draft, with local Vercel redirect emulation."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from urllib.parse import urlsplit,quote
import hashlib,json,sys,os,subprocess
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"qa"; OUT.mkdir(exist_ok=True); (OUT/"screenshots").mkdir(exist_ok=True)
BASE="/insights/research/"
PAGES={"home":"/","about":"/about.html","insights":"/insights/","articles":"/insights/articles/","research":BASE,**{s:BASE+s+"/" for s in ("banking-financial-intermediation-age-of-ai","power-sector-ai-changing-economics-electricity","oil-and-gas-engineering-innovation-and-ai","ai-automotive-engineering-manufacturing","ai-evolving-telecommunications-business","reimagining-job-roles-and-families","dcbr-engine","regwatch","governed-research-state")}}
PAGES.update({"archive":"/insights/articles/archive.html","industry":"/insights/articles/industry-insights/","automotive":"/insights/articles/industry-insights/automotive/","telecom":"/insights/articles/industry-insights/telecommunications/","automotive-article":"/insights/articles/industry-insights/automotive/ai-automotive-manufacturing.html","telecom-article":"/insights/articles/industry-insights/telecommunications/ai-telecom-networks.html","older-article":"/insights/articles/ai-amplification-vs-corroboration.html","cross-published":"/insights/articles/when-ai-changes-world-around-enterprise.html"})
PAGES["catalogue"]="/insights/publications/"
PAGES["commissioned"]="/commissioned-research.html"
REGISTRY=json.loads((ROOT/"data/publications.json").read_text())["publications"]
EDITORIAL=json.loads((ROOT/"data/publication-editorial.json").read_text())
REPORTS=sorted(sorted([p for p in REGISTRY if p["type"]=="institutional_report" and p["standing"]=="published"],key=lambda p:(p["title"],p["id"])),key=lambda p:(p["date"][:7],p.get("pending_release")=="first_publication",p["date"]),reverse=True)
LATEST=REPORTS[:EDITORIAL["research_latest_limit"]]
INDUSTRIES=sorted({i for p in REPORTS for i in p["industries"]})
COLLECTIONS={("collection-"+i.lower().replace(" ","-")):("/insights/publications/?type=institutional_report&industry="+quote(i),i,[p for p in REPORTS if i in p["industries"]]) for i in INDUSTRIES}
if any(not p["industries"] for p in REPORTS): COLLECTIONS["collection-enterprise"]=("/insights/publications/?type=institutional_report&scope=enterprise","Enterprise research",[p for p in REPORTS if not p["industries"]])
PAGES.update({name:entry[0] for name,entry in COLLECTIONS.items()})
def catalogue_ready(page):
    page.locator('#catalogue-controls[data-ready="true"]').wait_for(state="visible",timeout=10000)

SIZES={"desktop":(1440,1000),"tablet":(768,1024),"mobile":(390,844)}
redirects={r["source"]:r["destination"] for r in json.loads((ROOT/"vercel.json").read_text())["redirects"]}
class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path).path
        if path in redirects:
            self.send_response(308);self.send_header("Location",redirects[path]);self.end_headers();return
        super().do_GET()
SITE=Path(os.environ.get("PUBLIC_SITE_ROOT",str(ROOT))).resolve()
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(SITE)))
Thread(target=server.serve_forever,daemon=True).start()
origin=os.environ.get("INSIGHTS_ORIGIN",f"http://127.0.0.1:{server.server_port}").rstrip("/")
if not os.environ.get("INSIGHTS_ORIGIN"):
    subprocess.run(["node","scripts/generate_discovery_destinations.mjs","--qa-growth"],cwd=ROOT,check=True)
    if SITE!=ROOT:
        import shutil
        (SITE/"qa").mkdir(exist_ok=True)
        shutil.copy2(ROOT/"qa/research-growth.html",SITE/"qa/research-growth.html")

results=[]; failures=[]; observations=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    for device,(w,h) in SIZES.items():
        context=browser.new_context(viewport={"width":w,"height":h},accept_downloads=True)
        for name,path in PAGES.items():
            page=context.new_page();requests=[];errors=[]
            page.on("request",lambda r:requests.append(r.url))
            page.on("pageerror",lambda e:errors.append(str(e)))
            try:
                response=page.goto(origin+path,wait_until="domcontentloaded",timeout=30000)
                if urlsplit(path).path=="/insights/publications/": catalogue_ready(page)
                try: page.evaluate("Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,3500))])")
                except Exception: pass
                # Full-page capture must not race remote or lazy image decoding.
                page.evaluate("""async()=>{for(const i of document.images)i.loading='eager';await Promise.race([Promise.all([...document.images].map(i=>i.decode().catch(()=>{}))),new Promise(r=>setTimeout(r,8000))])}""")
                page.screenshot(path=str(OUT/"screenshots"/f"{name}-{device}.png"),full_page=True,animations="disabled",timeout=30000)
                metrics=page.evaluate("""()=>({scrollWidth:document.documentElement.scrollWidth,viewport:innerWidth,h1:document.querySelector('h1')?.textContent?.trim(),images:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),canonical:document.querySelector('link[rel=canonical]')?.href})""")
                result={"page":name,"device":device,"status":response.status,"metrics":metrics,"page_errors":errors,"pdf_auto_requested":any(urlsplit(u).path.endswith("/report.pdf") for u in requests)}
                if response.status!=200 or metrics["scrollWidth"]>w+2 or result["pdf_auto_requested"]: failures.append(result)
                if metrics["images"] or errors: observations.append(result)
                if metrics["images"]: failures.append({"page":name,"device":device,"image_load":metrics["images"]})
                nav_research=page.locator('.nav-links a[href="/insights/research/"]')
                result["research_nav_links"]=nav_research.count()
                if result["research_nav_links"]!=1: failures.append({"research_nav":name,"device":device,"count":result["research_nav_links"]})
                nav_about=page.locator('.nav-links a[href="/about.html"]')
                if nav_about.count()!=1: failures.append({"about_nav":name,"device":device,"count":nav_about.count()})
                if page.locator('.nav-links a[href="/intellectual-network.html"]').count()!=1: failures.append({"network_nav":name,"device":device})
                if name=="about":
                    if metrics["h1"]!="The enterprise is never quite finished" or metrics["canonical"]!="https://epistamate.com/about.html": failures.append({"about_identity":device})
                    expected_about_links=["https://abhishek-sinha-bgl.github.io/about.html","https://www.linkedin.com/in/abhishek-sinha-bgl","https://orcid.org/0009-0006-1638-9614","https://www.thinkers360.com/tl/profiles/view/33650","/insights/research/"]
                    actual_about_links=page.locator("main article a").evaluate_all("(els)=>els.map(a=>a.getAttribute('href'))")
                    if actual_about_links!=expected_about_links or page.locator('.nav-links a[aria-current="page"][href="/about.html"]').count()!=1: failures.append({"about_links":device,"actual":actual_about_links})
                    if "My professional experience shapes the inquiry, while AI helps me explore unfamiliar possibilities, challenge interpretations and reconsider my own understanding." not in page.locator("main article").inner_text(): failures.append({"about_accepted_text":device})
                    if page.locator(".professional-profiles a").evaluate_all("(els)=>els.map(a=>a.getAttribute('href'))")!=["https://www.linkedin.com/in/abhishek-sinha-bgl","https://orcid.org/0009-0006-1638-9614","https://www.thinkers360.com/tl/profiles/view/33650"]: failures.append({"professional_profiles":device})
                    if errors: failures.append({"about_page_errors":device,"errors":errors})
                footer_links=page.locator('.footer-links a')
                actual_footer=footer_links.evaluate_all("(els)=>els.map(a=>[a.getAttribute('href'),a.textContent.trim()])")
                expected_footer=[["/commissioned-research.html","Commissioned research"],["/possibilities.html","Possibilities"],["/workshop.html","Workshop"],["/strategy.html","Strategy"],["/epistamate_demo.html","Research Workspace"],["/advisory.html","Advisory"],["/assurance.html","Assurance"],["/engine.html","How it works"],["/insights/research/","Research"],["/insights/","Insights"],["/about.html","About"],["/intellectual-network.html","Our intellectual network"],["/commissioned-research.html#enquiry","Get in touch"]]
                if actual_footer!=expected_footer: failures.append({"footer_links":name,"device":device,"actual":actual_footer})
                if name=="home" and page.locator('.home-entry-actions a[href="/insights/research/"]').count()!=1: failures.append({"home_research_action":device})
                if name=="insights":
                    first=page.locator(".hub-record").first
                    expected=sorted(sorted(REGISTRY,key=lambda p:p["title"]),key=lambda p:(p["date"][:7],p.get("pending_release")=="first_publication",p["date"]),reverse=True)[:EDITORIAL["insights_recent_limit"]]
                    result["first_recent_top"]=first.bounding_box()["y"]
                    result["first_recent_bottom"]=first.locator("h3").bounding_box()["y"]+first.locator("h3").bounding_box()["height"]
                    actual=page.locator(".hub-record h3 a").evaluate_all("(els)=>els.map(a=>a.getAttribute('href'))")
                    if actual!=[p["discovery_url"] for p in expected]: failures.append({"overview_order":device,"actual":actual})
                    if result["first_recent_bottom"]>h: failures.append({"overview_first_title_below_viewport":device,"bottom":result["first_recent_bottom"]})
                    if not page.locator("#hub-q").is_visible() or page.locator(".hub-destination").count()!=2: failures.append({"overview_entry":device})
                if name=="research":
                    result["featured_top"]=page.locator(".research-report-grid").bounding_box()["y"]
                    result["report_grid_columns"]=page.locator(".research-report-grid").evaluate("(el)=>getComputedStyle(el).gridTemplateColumns.split(' ').length")
                    if result["report_grid_columns"]!={"desktop":4,"tablet":2,"mobile":1}[device] or page.locator(".research-report-grid .publication-feature").count()!=len(LATEST): failures.append({"report_grid":device,"columns":result["report_grid_columns"]})
                    latest=page.locator(".research-report-grid .publication-cover-link").evaluate_all("(els)=>els.map(a=>a.getAttribute('href'))")
                    if latest!=[p["discovery_url"] for p in LATEST]: failures.append({"latest_report_order":device,"actual":latest})
                    for image in page.locator(".research-report-grid .publication-cover").all():
                        image.scroll_into_view_if_needed()
                        image.evaluate("(im)=>im.decode()")
                        size=image.evaluate("(im)=>[im.naturalWidth,im.naturalHeight]")
                        if size!=[680,896]: failures.append({"portfolio_cover_size":device,"size":size})
                    page.evaluate("window.scrollTo(0,0)")
                    industry_links=page.locator("#research-by-industry .research-discovery-link")
                    if industry_links.count()!=len(INDUSTRIES)+int(any(not p["industries"] for p in REPORTS)): failures.append({"research_industry_coverage":device})
                    if page.locator("#research-by-industry .research-discovery-links").first.locator(":scope > .research-discovery-link").count()>EDITORIAL["research_industry_inline_limit"]+1: failures.append({"research_navigation_bound":device})
                    if page.locator(".research-portfolio-motif").count()!=1: failures.append({"portfolio_motif":device})
                    if result["featured_top"]>=h: failures.append({"catalogue_feature_below_viewport":device,"y":result["featured_top"]})
                    result["forthcoming_cards"]=page.locator(".research-forthcoming-card").count()
                    result["forthcoming_motifs"]=page.locator(".research-industry-motif svg").count()
                    if result["forthcoming_motifs"]!=0: failures.append({"industry_motifs":device})
                    result["commissioned_contact"]=page.locator('#commissioned-research a[href="/commissioned-research.html"]').count()
                    if result["forthcoming_cards"]!=0 or result["commissioned_contact"]!=1: failures.append({"research_offering":device,"cards":result["forthcoming_cards"],"contacts":result["commissioned_contact"]})
                if name in COLLECTIONS:
                    _,label,expected=COLLECTIONS[name]
                    expected_heading=label if name=="collection-enterprise" else label+" research"
                    actual=page.locator(".catalogue-record:visible").evaluate_all("(els)=>els.map(a=>a.id)")
                    result["collection_count"]=len(actual)
                    if metrics["h1"]!=expected_heading or actual!=["publication-"+p["id"] for p in expected]: failures.append({"collection_identity":name,"device":device,"actual":actual,"heading":metrics["h1"]})
                    if page.locator(".catalogue-record:visible .catalogue-cover img:visible").count()!=len(expected) or not page.locator("#catalogue-context").is_visible(): failures.append({"collection_presentation":name,"device":device})
                    if page.locator("#catalogue-count").inner_text()!=f"{len(expected)} of {len(expected)} report"+("s" if len(expected)!=1 else ""): failures.append({"collection_count":name,"device":device})
                    if errors: failures.append({"collection_errors":name,"device":device,"errors":errors})
                if name in ("archive","industry","automotive","telecom","automotive-article","telecom-article","older-article","cross-published"):
                    actual=page.locator(".nav-links a").evaluate_all("(els)=>els.map(a=>a.getAttribute('href'))")
                    if actual!=["/commissioned-research.html","/possibilities.html","/#applications","/engine.html","/insights/research/","/insights/","/intellectual-network.html","/about.html"]: failures.append({"primary_nav":name,"device":device,"actual":actual})
                    if name=="archive" and page.locator(".article-card").count()!=sum(p["type"] in ("article","essay") for p in REGISTRY): failures.append({"archive_coverage":device})
                if page.locator(".publication-skip").count() or name=="about":
                    page.keyboard.press("Tab")
                    result["first_tab"]=page.evaluate("document.activeElement.textContent.trim()")
                    if result["first_tab"]!="Skip to main content": failures.append({"page":name,"device":device,"keyboard":result["first_tab"]})
                    else:
                        page.keyboard.press("Enter")
                        # Keyboard activation can complete fragment navigation on a later browser tick.
                        # Preserve the same strict target assertion, allowing the navigation to settle.
                        try: page.wait_for_function("location.hash === '#main-content'", timeout=5000)
                        except Exception: pass
                        result["skip_target"]=urlsplit(page.url).fragment
                        if result["skip_target"]!="main-content": failures.append({"page":name,"device":device,"skip_target":result["skip_target"]})
                if path.startswith("/insights/") or name=="about":
                    toggle=page.locator(".nav-toggle")
                    if toggle.count() and toggle.is_visible():
                        toggle.focus();page.keyboard.press("Enter")
                        result["keyboard_menu_open"]=toggle.get_attribute("aria-expanded")=="true"
                        if not nav_about.is_visible(): failures.append({"about_nav_hidden":name,"device":device})
                        if not nav_research.is_visible(): failures.append({"research_nav_hidden":name,"device":device})
                        page.keyboard.press("Enter")
                        result["keyboard_menu_closed"]=toggle.get_attribute("aria-expanded")=="false"
                        if not (result["keyboard_menu_open"] and result["keyboard_menu_closed"]): failures.append({"page":name,"device":device,"keyboard_menu":"failed"})
                results.append(result)
            except Exception as e: failures.append({"page":name,"device":device,"error":str(e)})
            finally: page.close()
        if not os.environ.get("INSIGHTS_ORIGIN"):
            growth=context.new_page()
            growth.goto(origin+"/qa/research-growth.html",wait_until="domcontentloaded")
            growth.locator(".research-discovery-more summary").wait_for()
            top=growth.locator(".research-report-grid").bounding_box()["y"]
            inline=growth.locator(".research-discovery-links").first.locator(":scope > .research-discovery-link").count()
            all_links=growth.locator(".research-discovery-link").count()
            if top>=h or inline>EDITORIAL["research_industry_inline_limit"]+1 or all_links<36 or growth.locator(".research-discovery-more").get_attribute("open") is not None: failures.append({"growth_nav":device,"top":top,"inline":inline,"all":all_links})
            growth.screenshot(path=str(OUT/"screenshots"/f"research-growth-collapsed-{device}.png"),full_page=False,animations="disabled")
            growth.locator(".research-discovery-more summary").focus();growth.keyboard.press("Enter")
            if not growth.locator(".research-discovery-more").get_attribute("open")=="" or growth.locator(".research-discovery-more .research-discovery-link:visible").count()<32: failures.append({"growth_keyboard":device})
            growth.screenshot(path=str(OUT/"screenshots"/f"research-growth-expanded-{device}.png"),full_page=True,animations="disabled")
            results.append({"page":"research-growth","device":device,"latest_top":top,"inline":inline,"all_links":all_links})
            growth.close()
        context.close()
    ctx=browser.new_context(accept_downloads=True)
    page=ctx.new_page()
    page.goto(origin+"/insights/publications/")
    catalogue_ready(page)
    registry=json.loads((ROOT/"data/publications.json").read_text())["publications"]
    expected_count=len(registry)
    auto_reports=sum(p["type"]=="institutional_report" and "Automotive" in p["industries"] for p in registry)
    telecom_publications=sum("Telecommunications" in p["industries"] for p in registry)
    if page.locator(".catalogue-record").count()!=expected_count: failures.append({"catalogue_total":"mismatch"})
    page.locator("#q").fill("Toyota-not-a-published-record")
    if page.locator(".catalogue-record:visible").count()!=0 or not page.locator("#catalogue-empty").is_visible(): failures.append({"catalogue_empty":"failed"})
    page.locator("button[type=reset]").click()
    page.wait_for_function("document.querySelectorAll('.catalogue-record:not([hidden])').length === "+str(expected_count))
    page.locator("#type").select_option("institutional_report")
    page.locator("#industry").select_option("Automotive")
    if page.locator(".catalogue-record:visible").count()!=auto_reports: failures.append({"catalogue_intersection":"failed"})
    page.goto(origin+"/insights/publications/?industry=Telecommunications")
    catalogue_ready(page)
    if page.locator("#industry").input_value()!="Telecommunications" or page.locator(".catalogue-record:visible").count()!=telecom_publications: failures.append({"catalogue_deep_link":"failed"})
    # Representative discovery paths, not just direct page requests.
    page.goto(origin+BASE)
    page.locator('main a[href="/insights/publications/?type=institutional_report"]').first.click()
    catalogue_ready(page)
    page.locator("#industry").select_option("Power Sector")
    if page.locator("#publication-power-sector-ai-changing-economics-electricity:visible").count()!=1: failures.append({"power_sector_research_discovery":"failed"})
    page.goto(origin+"/insights/")
    page.locator('main a[href="/insights/publications/?industry=Power%20Sector"]').first.click()
    catalogue_ready(page)
    if page.locator("#industry").input_value()!="Power Sector" or page.locator("#publication-power-sector-ai-changing-economics-electricity:visible").count()!=1: failures.append({"power_sector_industry_discovery":"failed"})
    page.locator("#q").fill("Changing Economics of Electricity")
    if page.locator(".catalogue-record:visible").count()!=1 or page.locator("#publication-power-sector-ai-changing-economics-electricity:visible").count()!=1: failures.append({"power_sector_search":"failed"})
    page.locator("#publication-power-sector-ai-changing-economics-electricity h2 a").click()
    if urlsplit(page.url).path!="/insights/research/power-sector-ai-changing-economics-electricity/": failures.append({"power_sector_detail_journey":"failed"})
    page.goto(origin+"/insights/")
    page.locator("#hub-q").fill("Agentic SOC")
    page.locator(".hub-search button").click()
    catalogue_ready(page)
    if urlsplit(page.url).path!="/insights/publications/" or page.locator("#q").input_value()!="Agentic SOC" or page.locator("#publication-agentic-soc:visible").count()!=1: failures.append({"overview_search":"failed"})
    page.goto(origin+"/insights/")
    page.locator('main a[href="/insights/publications/"]').first.click()
    catalogue_ready(page)
    if urlsplit(page.url).path!="/insights/publications/": failures.append({"insights_catalogue":"failed"})
    page.goto(origin+BASE)
    page.locator('main a[href="/insights/publications/?type=institutional_report"]').first.click()
    catalogue_ready(page)
    if page.locator("#type").input_value()!="institutional_report" or page.locator(".catalogue-record:visible").count()!=sum(p["type"]=="institutional_report" for p in REGISTRY): failures.append({"research_catalogue":"failed"})
    page.goto(origin+"/insights/")
    page.locator('main a[href="/insights/publications/?theme=Organisational%20design"]').first.click()
    catalogue_ready(page)
    if page.locator("#theme").input_value()!="Organisational design" or page.locator(".catalogue-record:visible").count()!=sum("Organisational design" in p["themes"] for p in REGISTRY): failures.append({"theme_catalogue":"failed"})
    page.goto(origin+"/insights/articles/industry-insights/automotive/")
    page.locator('main a[href="/insights/research/ai-automotive-engineering-manufacturing/"]').first.click()
    if urlsplit(page.url).path!="/insights/research/ai-automotive-engineering-manufacturing/": failures.append({"industry_report_journey":"failed"})
    # Banking must be immediately visible as the latest report and lead to its own institutional collection.
    page.goto(origin+BASE)
    if page.locator(".research-report-grid .publication-cover-link").first.get_attribute("href")!=LATEST[0]["discovery_url"]: failures.append({"latest_report":"failed"})
    page.locator('#research-by-industry a[href="/insights/publications/?type=institutional_report&industry=Banking"]').click()
    catalogue_ready(page)
    if page.locator("#catalogue-title").inner_text()!="Banking research" or page.locator("#publication-banking-financial-intermediation-age-of-ai:visible").count()!=1: failures.append({"banking_collection":"failed"})
    page.locator("#publication-banking-financial-intermediation-age-of-ai h2 a").click()
    if urlsplit(page.url).path!="/insights/research/banking-financial-intermediation-age-of-ai/" or page.locator('time[datetime="2026-12-10"]').count()!=1: failures.append({"banking_detail_date":"failed"})
    # Actual Research-originated sector and provisional enterprise routes; all records, not just recent ones.
    for name,(path,label,expected) in COLLECTIONS.items():
        page.goto(origin+BASE)
        link=page.locator(f'#research-by-industry a[href="{path}"]')
        if not link.is_visible(): page.locator(".research-discovery-more summary").click()
        link.click();catalogue_ready(page)
        if page.locator(".catalogue-record:visible").count()!=len(expected) or page.locator("#type").input_value()!="institutional_report": failures.append({"research_collection_journey":name})
        if page.locator("#catalogue-related").get_attribute("href")!=("/insights/publications/" if name=="collection-enterprise" else "/insights/publications/?industry="+quote(label)): failures.append({"related_route":name})
        page.locator("#catalogue-related").click();catalogue_ready(page)
        if page.locator("#type").input_value()!="": failures.append({"broader_collection":name})
        page.goto(origin+path);catalogue_ready(page)
        page.locator("#catalogue-context a").first.click()
        if urlsplit(page.url).path!=BASE: failures.append({"research_back":name})
    page.goto(origin+"/insights/publications/?type=institutional_report&scope=enterprise");catalogue_ready(page)
    if page.locator("#scope").input_value()!="enterprise" or page.locator("#industry").input_value()!="": failures.append({"enterprise_scope":"failed"})
    page.locator("#industry").select_option("Automotive")
    if page.locator("#scope").input_value()!="" or page.locator(".catalogue-record:visible").count()!=auto_reports: failures.append({"scope_transition":"failed"})
    page.locator("button[type=reset]").click()
    page.wait_for_function("document.querySelectorAll('.catalogue-record:not([hidden])').length === "+str(expected_count))
    if page.locator("#catalogue-title").inner_text()!="Explore the publications.": failures.append({"context_reset":"failed"})
    nojs=browser.new_context(java_script_enabled=False)
    nj=nojs.new_page();nj.goto(origin+"/insights/publications/")
    if nj.locator(".catalogue-record h2 a:visible").count()!=expected_count: failures.append({"catalogue_no_js":"failed"})
    nj.goto(origin+"/insights/publications/?type=institutional_report&industry=Power%20Sector")
    if nj.locator(".catalogue-fallback details").count()!=len(INDUSTRIES)+int(any(not p["industries"] for p in REPORTS)): failures.append({"nojs_directory":"failed"})
    power=nj.locator(".catalogue-fallback details").filter(has_text="Power Sector")
    power.locator("summary").click()
    if power.locator('a[href="/insights/research/power-sector-ai-changing-economics-electricity/"]').count()!=1: failures.append({"nojs_sector":"failed"})
    power.locator('a[href="/insights/research/power-sector-ai-changing-economics-electricity/"]').click()
    if urlsplit(nj.url).path!="/insights/research/power-sector-ai-changing-economics-electricity/": failures.append({"nojs_reader_journey":"failed"})
    nj.goto(origin+"/insights/publications/?type=institutional_report&industry=Banking")
    banking=nj.locator(".catalogue-fallback details").filter(has_text="Banking")
    banking.locator("summary").click()
    banking.locator('a[href="/insights/research/banking-financial-intermediation-age-of-ai/"]').click()
    if urlsplit(nj.url).path!="/insights/research/banking-financial-intermediation-age-of-ai/": failures.append({"banking_nojs_journey":"failed"})
    nojs.close()
    page.goto(origin+BASE)
    for name,path in PAGES.items():
        if not path.startswith(BASE) or path==BASE: continue
        page.goto(origin+BASE)
        target=page.locator(f'main a[href="{path}"]')
        if target.count()==0:
            page.goto(origin+"/insights/publications/")
            catalogue_ready(page)
            target=page.locator(f'.catalogue-record h2 a[href="{path}"]')
        target.first.click()
        if urlsplit(page.url).path!=path: failures.append({"publication_navigation":name})
    job=PAGES["reimagining-job-roles-and-families"]
    page.goto(origin+job)
    page.locator('main a[href="/insights/research/#commissioned-research"]').click()
    if urlsplit(page.url).path!=BASE or urlsplit(page.url).fragment!="commissioned-research" or not page.locator("#commissioned-research").is_visible(): failures.append({"commissioned_research_navigation":page.url})
    page.goto(origin+job)
    read=page.locator("#read-pdf")
    href=read.get_attribute("href")
    r=ctx.request.get(origin+href)
    digest=hashlib.sha256(r.body()).hexdigest()
    if r.status!=200 or "application/pdf" not in r.headers.get("content-type","") or digest!="156d471cca0d20a3ae106aff2e2b73d83f2eb4a186405e97aadb782f492445bc": failures.append({"read_pdf":r.status,"sha256":digest})
    # Exercise the read link itself; Chromium can open its PDF viewer or hand off
    # to the browser download handler depending on its headless viewer build.
    with page.expect_request(lambda request: urlsplit(request.url).path==href,timeout=15000) as read_event:
        read.focus();page.keyboard.press("Enter")
    if read_event.value.method!="GET": failures.append({"read_link_method":read_event.value.method})
    page.goto(origin+job)
    with page.expect_download() as event: page.locator("#download-pdf").click()
    downloaded=hashlib.sha256(Path(event.value.path()).read_bytes()).hexdigest()
    if downloaded!=digest: failures.append({"download_pdf":downloaded})
    manifest=json.loads((ROOT/"docs/industry-report-release-manifest.json").read_text())
    for slug,record in manifest.items():
        page.goto(origin+BASE+slug+"/")
        href=page.locator("#read-pdf").get_attribute("href")
        r=ctx.request.get(origin+href)
        if r.status!=200 or hashlib.sha256(r.body()).hexdigest()!=record["pdf_sha256"]: failures.append({"industry_read_pdf":slug,"status":r.status})
        with page.expect_download() as event: page.locator("#download-pdf").click()
        if hashlib.sha256(Path(event.value.path()).read_bytes()).hexdigest()!=record["pdf_sha256"]: failures.append({"industry_download_pdf":slug})
    for source,dest in redirects.items():
        if not source.startswith("/blog"): continue
        r=ctx.request.get(origin+source,max_redirects=0)
        if r.status not in (301,308) or urlsplit(r.headers.get("location","")).path!=dest: failures.append({"redirect":source,"status":r.status})
    browser.close()
server.shutdown()
summary={"renders":len(results),"results":results,"failures":failures,"observations":observations,"read_pdf_sha256":digest,"download_pdf_sha256":downloaded,"origin":origin,"limitation":"Hosted Chromium when INSIGHTS_ORIGIN is provided; otherwise local Chromium with emulated redirects. External DOI endpoints checked separately."}
(OUT/"browser-results.json").write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
sys.exit(bool(failures))
