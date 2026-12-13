"""Browser examination of research-led pages and non-transmitting enquiry. Run against isolated public-build."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from urllib.parse import urlsplit,parse_qs
import json,sys
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/"qa";OUT.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT/"public-build")))
Thread(target=server.serve_forever,daemon=True).start()
origin=f"http://127.0.0.1:{server.server_port}"
routes={"home":"/","commissioned":"/commissioned-research.html","research":"/insights/research/","catalogue":"/insights/publications/?type=institutional_report","about":"/about.html","possibilities":"/possibilities.html","strategy":"/strategy.html","workshop":"/workshop.html","advisory":"/advisory.html","assurance":"/assurance.html","foundation":"/engine.html","workspace":"/epistamate_demo.html"}
screens=OUT/"research-led-screens";screens.mkdir(exist_ok=True)
sizes={"desktop":(1440,1000),"tablet":(768,1024),"mobile":(390,844)}
results=[];failures=[];enquiry=[]
with sync_playwright() as p:
 browser=p.chromium.launch(args=["--no-sandbox"])
 for device,(w,h) in sizes.items():
  ctx=browser.new_context(viewport={"width":w,"height":h},permissions=["clipboard-read","clipboard-write"])
  for name,route in routes.items():
   page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
   resp=page.goto(origin+route,wait_until="domcontentloaded")
   if name=="catalogue":page.wait_for_selector(".catalogue-record:visible")
   page.evaluate("""async()=>{for(const i of document.images)i.loading='eager';await Promise.race([Promise.all([...document.images].map(i=>i.decode().catch(()=>{}))),new Promise(r=>setTimeout(r,5000))]);await Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,2500))])}""")
   result=page.evaluate("""()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,h1:document.querySelector('h1')?.innerText,failedImages:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src),nav:[...document.querySelectorAll('.nav-links a')].map(a=>a.getAttribute('href')),covers:[...document.querySelectorAll('img[src$="portfolio-cover.jpg"]')].map(i=>({src:i.getAttribute('src'),width:Math.round(i.getBoundingClientRect().width),height:Math.round(i.getBoundingClientRect().height)}))})""")
   result.update(name=name,device=device,status=resp.status,errors=errors)
   if resp.status!=200 or result["scrollWidth"]>w+2 or result["failedImages"] or errors or result["nav"].count("/commissioned-research.html")!=1:failures.append(result)
   if device!="desktop":
    page.locator(".nav-toggle").click()
    if not page.locator('.nav-links a[href="/commissioned-research.html"]').is_visible():failures.append({"nav_toggle":name,"device":device})
    page.locator(".nav-toggle").click()
   if name in ("home","commissioned","research","catalogue"):
    page.screenshot(path=str(screens/f"{name}-{device}.png"),full_page=True,animations="disabled")
   if name=="commissioned":
    requests=[];page.on("request",lambda req:requests.append((req.method,req.url)))
    page.locator("#enquiry-review").click()
    assert not page.locator("#enquiry-confirm").is_visible()
    for key,val in {"name":"Synthetic Executive","email":"synthetic@example.com","org":"Example Enterprise","role":"Strategy","question":"Could an existing industrial capability serve a new economic purpose?","timing":"Next quarter"}.items():page.locator("#enquiry-"+key).fill(val)
    assert page.locator("#enquiry-synthetic,#enquiry-test,#enquiry-failure").count()==0
    assert page.locator('a[href="mailto:hello@epistamate.com"]').count()>=1
    page.locator("#enquiry-review").click()
    assert page.locator("#enquiry-confirm").is_visible()
    assert "Synthetic Executive" in page.locator("#enquiry-summary").input_value()
    link=page.locator("#enquiry-open").get_attribute("href")
    parsed=urlsplit(link)
    assert parsed.scheme=="mailto" and parsed.path=="hello@epistamate.com"
    params=parse_qs(parsed.query)
    assert params["subject"]==["Enterprise research enquiry"]
    assert "synthetic@example.com" in params["body"][0]
    # Observe the actual click handler but prevent launching an external application.
    page.evaluate("""()=>document.querySelector('#enquiry-open').addEventListener('click',e=>e.preventDefault())""")
    page.locator("#enquiry-open").click()
    assert "cannot confirm" in page.locator("#enquiry-handoff-status").inner_text()
    assert page.locator("#enquiry-confirm").is_visible()
    page.locator("#enquiry-copy").click()
    page.wait_for_function("document.querySelector('#enquiry-handoff-status').textContent.includes('Enquiry copied')")
    assert page.evaluate("navigator.clipboard.readText()")==page.locator("#enquiry-summary").input_value()
    page.locator("#enquiry-edit").click()
    assert not page.locator("#enquiry-confirm").is_visible()
    assert page.locator("#enquiry-name").input_value()=="Synthetic Executive"
    page.locator("#enquiry-question").fill("Could changing customer activities alter growth? & what about 50%? Café")
    page.locator("#enquiry-review").click()
    assert "50%? Café" in parse_qs(urlsplit(page.locator("#enquiry-open").get_attribute("href")).query)["body"][0]
    # Exercise manual selection if the clipboard is unavailable.
    page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>Promise.reject(new Error('test'))}})")
    page.locator("#enquiry-copy").click()
    page.wait_for_function("document.querySelector('#enquiry-handoff-status').textContent.includes('Automatic copying is unavailable')")
    assert page.locator("#enquiry-summary").evaluate("(e)=>e.selectionStart===0&&e.selectionEnd===e.value.length")
    page.locator("#enquiry-timing").fill("Changed timing")
    assert not page.locator("#enquiry-confirm").is_visible()
    page.locator("#enquiry-review").click()
    assert "Changed timing" in page.locator("#enquiry-summary").input_value()
    assert not any(m!="GET" for m,u in requests)
    assert not any("synthetic@example.com" in u for m,u in requests)
    assert page.evaluate("localStorage.length===0&&sessionStorage.length===0")
    enquiry.append({"device":device,"empty_rejected":True,"review":True,"mailto_encoding":True,"handoff_not_sent":True,"copy":True,"manual_copy_fallback":True,"edit_preserves":True,"stale_review_invalidated":True,"no_submission_requests":True,"no_website_storage":True})
    page.screenshot(path=str(screens/f"enquiry-{device}.png"),full_page=False,animations="disabled")
   results.append(result);page.close()
  ctx.close()
 browser.close()
server.shutdown()
out={"renders":len(results),"enquiry_tests":enquiry,"failures":failures,"results":results,"standing":"Local Chromium against isolated static output; not hosted assurance."}
(OUT/"research-led-browser-results.json").write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!="results"},indent=2))
sys.exit(bool(failures))

