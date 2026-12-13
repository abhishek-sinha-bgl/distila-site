"""Focused actual browser examination of institutional narrative figures."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import json
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/"qa"; OUT.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT/"public-build")))
Thread(target=server.serve_forever,daemon=True).start()
origin=f"http://127.0.0.1:{server.server_port}";results=[]
routes=[("/commissioned-research.html","intel-wider-understanding"),("/insights/research/","intel-reconsideration"),("/insights/research/","intel-framework-evolution")]
with sync_playwright() as p:
 browser=p.chromium.launch(args=["--no-sandbox"])
 for device,(w,h) in {"desktop":(1440,1000),"tablet":(768,1024),"mobile":(390,844)}.items():
  page=browser.new_page(viewport={"width":w,"height":h})
  for route,id in routes:
   errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
   resp=page.goto(origin+route,wait_until="domcontentloaded")
   assert resp.status==200
   page.evaluate("Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,2500))])")
   fig=page.locator("#"+id)
   assert fig.count()==1 and fig.is_visible()
   metrics=fig.evaluate("""e=>({width:e.getBoundingClientRect().width,scroll:e.scrollWidth,client:e.clientWidth,pageWidth:document.documentElement.scrollWidth,viewport:innerWidth,caption:e.querySelector('figcaption').innerText,captionId:e.querySelector('figcaption').id,label:e.getAttribute('aria-labelledby'),minFont:Math.min(...[...e.querySelectorAll('.intel-node,.intel-node p,.intel-node li')].map(n=>parseFloat(getComputedStyle(n).fontSize))),nodeOverflow:[...e.querySelectorAll('.intel-node')].filter(n=>n.scrollWidth>n.clientWidth+2).length,columns:getComputedStyle(e.querySelector('.intel-flow')).gridTemplateColumns})""")
   assert metrics["pageWidth"]<=w+2 and metrics["scroll"]<=metrics["client"]+2 and metrics["nodeOverflow"]==0
   assert metrics["captionId"]==metrics["label"] and metrics["minFont"]>=13 and not errors
   if device=="mobile":assert len(metrics["columns"].split())==1
   fig.screenshot(path=str(OUT/f"{id}-{device}.png"),animations="disabled")
   results.append({"figure":id,"device":device,**metrics})
  page.close()
 browser.close()
server.shutdown()
(OUT/"institutional-figures-results.json").write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
