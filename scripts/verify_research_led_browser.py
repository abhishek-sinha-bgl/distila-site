"""Browser examination of research-led pages and non-transmitting enquiry. Run against isolated public-build."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from urllib.parse import urlsplit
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
  ctx=browser.new_context(viewport={"width":w,"height":h})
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
    page.locator("#enquiry-synthetic").check()
    page.locator("#enquiry-review").click()
    assert page.locator("#enquiry-confirm").is_visible()
    assert "Synthetic Executive" in page.locator("#enquiry-summary").inner_text()
    page.locator("#enquiry-failure").click()
    assert "Simulated delivery failure" in page.locator("#enquiry-status").inner_text()
    assert page.locator("#enquiry-confirm").is_visible()
    page.locator("#enquiry-edit").click()
    assert not page.locator("#enquiry-confirm").is_visible()
    page.locator("#enquiry-question").fill("Could a customer activity change our commercial opportunity?")
    page.locator("#enquiry-review").click();page.locator("#enquiry-test").click()
    assert "Nothing was transmitted or stored" in page.locator("#enquiry-status").inner_text()
    assert page.locator("#enquiry-question").input_value()==""
    assert not any(m!="GET" for m,u in requests)
    assert not any("synthetic@example.com" in u for m,u in requests)
    enquiry.append({"device":device,"empty_rejected":True,"review":True,"failure_retains":True,"edit":True,"test_ack":True,"cleared":True,"no_submission_requests":True})
    page.screenshot(path=str(screens/f"enquiry-{device}.png"),full_page=False,animations="disabled")
   results.append(result);page.close()
  ctx.close()
 browser.close()
server.shutdown()
out={"renders":len(results),"enquiry_tests":enquiry,"failures":failures,"results":results,"standing":"Local Chromium against isolated static output; not hosted assurance."}
(OUT/"research-led-browser-results.json").write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!="results"},indent=2))
sys.exit(bool(failures))

