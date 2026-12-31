"""Bounded network candidate checks. All growth fixtures are temporary and isolated."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import json, shutil, subprocess, tempfile, os
from urllib.parse import urlsplit, parse_qs, unquote
from playwright.sync_api import sync_playwright
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"public-build"
registry=json.loads((ROOT/"data/intellectual-network.json").read_text())
profiles=registry["collaborators"]
assert len({p["id"] for p in profiles})==len(profiles)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
def serve(folder):
 server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(folder)))
 Thread(target=server.serve_forever,daemon=True).start()
 return server,"http://127.0.0.1:"+str(server.server_port)
def local_checks(page,base):
 response=page.goto(base+"/intellectual-network.html",wait_until="domcontentloaded")
 assert response.status==200
 assert page.title()=="Our Intellectual Network | Epistamate"
 assert page.locator("h1").inner_text()=="A shared curiosity about a changing world"
 assert page.locator(".network-profile").count()==len(profiles)
 for p in profiles:
  card=page.locator("#profile-"+p["id"]).locator("..")
  assert card.locator("h3").inner_text()==p["name"]
  assert card.locator(".network-headline").inner_text()==p["headline"]
  for paragraph in p["profile"]:assert paragraph in card.inner_text()
  assert card.locator("img").count()==int(bool(p["photo"]))
  assert card.locator(".network-interests").count()==int(bool(p["intellectual_interests"]))
  assert card.locator("a").count()==len(p["links"])
  for link in p["links"]:assert card.locator('a[href="'+link["url"]+'"]').count()==1
 if len(profiles)<=8:assert not page.locator("#network-controls").is_visible()
 assert page.locator("form").count()==0
 href=page.get_by_role("link",name="Start a conversation").get_attribute("href")
 u=urlsplit(href);assert u.scheme=="mailto" and u.path=="hello@epistamate.com"
 assert parse_qs(u.query)["subject"]==["Epistamate collaborative inquiry"]
 invitation=page.locator(".network-invitation")
 assert invitation.get_by_role("heading",name="An inquiry can begin with a question",exact=True).count()==1
 assert invitation.get_by_role("link",name="commissioned research",exact=True).get_attribute("href")=="/commissioned-research.html"
 assert page.locator('link[rel="canonical"]').get_attribute("href")=="https://epistamate.com/intellectual-network.html"
 assert page.locator('meta[property="og:url"]').get_attribute("content")=="https://epistamate.com/intellectual-network.html"
 assert page.locator('meta[property="og:image"]').get_attribute("content")=="https://epistamate.com/intellectual-network-social.jpg"
 assert page.locator('meta[property="og:image:width"]').get_attribute("content")=="1200"
 assert page.locator('meta[property="og:image:height"]').get_attribute("content")=="630"
 assert page.locator('meta[name="twitter:card"]').get_attribute("content")=="summary_large_image"
 assert page.locator("nav a[href='/intellectual-network.html'][aria-current='page']").count()==1
 assert page.locator(".footer-links a[href='/intellectual-network.html']").count()==1
 assert page.locator("main").count()==1 and page.locator("h1").count()==1
 assert page.evaluate("new Set([...document.querySelectorAll('[id]')].map(e=>e.id)).size===document.querySelectorAll('[id]').length")
 assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
 assert page.locator(".network-grid").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns.split(' ').length")==(1 if page.viewport_size["width"]<=720 else 2)
 # A real keyboard path to the mailto link without launching or sending email.
 page.get_by_role("link",name="Start a conversation").focus()
 assert page.evaluate("document.activeElement.textContent.includes('Start a conversation')")
 assert page.get_by_role("link",name="Start a conversation").evaluate("(e)=>getComputedStyle(e).outlineStyle")!="none"
 return {"viewport":page.viewport_size,"profiles":len(profiles),"document_width":page.evaluate("document.documentElement.scrollWidth"),"document_height":page.evaluate("document.documentElement.scrollHeight"),"layout":"PASS","mailbox":"PASS; not sent"}
def snapshot(page,base,name):
 if not os.environ.get("NETWORK_REVIEW_DIR"):return
 dest=Path(os.environ["NETWORK_REVIEW_DIR"]);dest.mkdir(parents=True,exist_ok=True)
 page.goto(base+"/intellectual-network.html",wait_until="domcontentloaded")
 page.evaluate("document.fonts.ready")
 page.screenshot(path=str(dest/(name+".jpg")),type="jpeg",quality=85,full_page=True)
with Image.open(BUILD/"intellectual-network-social.jpg") as im:assert im.size==(1200,630) and im.format=="JPEG"
assert not (BUILD/"data/intellectual-network.json").exists()
assert not (BUILD/"templates/intellectual-network.html").exists()
server,base=serve(BUILD)
out={"current":[],"links":{}}
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch()
  for w,h in [(1440,900),(768,1024),(390,844),(320,740)]:
   ctx=browser.new_context(viewport={"width":w,"height":h})
   page=ctx.new_page();errors=[];posts=[]
   page.on("pageerror",lambda e:errors.append(str(e)))
   page.on("request",lambda req:posts.append(req.url) if req.method=="POST" else None)
   out["current"].append(local_checks(page,base))
   if w in (1440,390):snapshot(page,base,"desktop" if w==1440 else "mobile")
   assert not errors and not posts,(errors,posts)
   ctx.close()
  page=browser.new_page(viewport={"width":1280,"height":900})
  for route,selector,labels in [("/","main",["Meet our network and propose an inquiry →"]),("/about.html","main",["Intellectual collaboration →","our intellectual network"]),("/insights/research/","#research-perspective",["Meet our intellectual network"])]:
   page.goto(base+route,wait_until="domcontentloaded")
   links=page.locator(selector+" a[href='/intellectual-network.html']")
   assert [" ".join(x.inner_text().split()) for x in links.all()]==labels,route
   for i,label in enumerate(labels):
    page.goto(base+route,wait_until="domcontentloaded")
    link=page.locator(selector+" a[href='/intellectual-network.html']").nth(i)
    assert link.is_visible() and " ".join(link.inner_text().split())==label,route
    link.click();assert urlsplit(page.url).path=="/intellectual-network.html"
   out["links"][route]={"status":"PASS","actions":labels}
  ctx=browser.new_context(java_script_enabled=False)
  nojs=ctx.new_page();nojs.goto(base+"/intellectual-network.html")
  assert nojs.locator(".network-profile:visible").count()==len(profiles)
  assert nojs.get_by_role("link",name="Start a conversation").is_visible()
  ctx.close()
  # Isolated 42-profile fixture (not in source or public-build).
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp)
   for f in ["data/intellectual-network.json","data/public-boundary.json","scripts/generate_intellectual_network.mjs","templates/intellectual-network.html","index.html","intellectual-network.js","intellectual-network.css","distilapp.css","research-led.css"]:
    (p/f).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/f,p/f)
   reg=json.loads((p/"data/intellectual-network.json").read_text())
   for i in range(40):
    reg["collaborators"].append({"id":"fixture-"+str(i),"name":"Fixture Person "+str(i),"headline":"Test fixture","profile":["Synthetic fixture only."],"experience":["Fixture Engineering" if i%2==0 else "Fixture Finance"],"intellectual_interests":["Fixture Robotics" if i%3==0 else "Fixture Economics"],"photo":None,"links":[]})
   (p/"data/intellectual-network.json").write_text(json.dumps(reg))
   subprocess.run(["node",str(p/"scripts/generate_intellectual_network.mjs")],check=True)
   fserver,fbase=serve(p)
   try:
    pg=browser.new_page(viewport={"width":390,"height":844})
    pg.goto(fbase+"/intellectual-network.html",wait_until="domcontentloaded")
    assert pg.locator("#network-controls").is_visible()
    assert pg.locator(".network-profile:visible").count()==8
    assert pg.locator("#network-page").inner_text()=="Page 1 of "+str((len(reg["collaborators"])+7)//8)
    pg.locator("#network-next").click()
    assert pg.locator("#network-page").inner_text().startswith("Page 2 of")
    assert pg.locator("#network-profiles").evaluate("(e)=>document.activeElement===e")
    pg.locator("#network-query").fill("Fixture Person 39")
    assert pg.locator(".network-profile:visible").count()==1
    assert pg.locator(".network-profile:visible h3").inner_text()=="Fixture Person 39"
    pg.locator("#network-clear").click()
    pg.locator("#network-experience").select_option("Fixture Engineering")
    pg.locator("#network-interest").select_option("Fixture Robotics")
    assert pg.locator("#network-count").inner_text().startswith("7 of ")
    assert pg.locator(".network-profile:visible").count()==7
    pg.locator("#network-query").fill("no matching name")
    assert pg.locator(".network-profile:visible").count()==0
    assert "no matching profiles" in pg.locator("#network-count").inner_text()
    pg.locator("#network-clear").click()
    assert pg.locator(".network-profile:visible").count()==8
    assert pg.locator("#network-query").evaluate("(e)=>document.activeElement===e")
    assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth")
    out["growth"]={"profiles":len(reg["collaborators"]),"page_size":8,"pagination":"PASS","name":"PASS","experience_and_interest":"PASS","empty_and_clear":"PASS","focus":"PASS","mobile":"PASS"}
    pg.close()
   finally:fserver.shutdown();fserver.server_close()
   # Unknown/unapproved photo and unsafe links must fail generation.
   for key,val in [("photo",{"path":"assets/network/unapproved.jpg","alt":"Fixture"}),("links",[{"label":"Bad","url":"javascript:alert(1)"}])]:
    bad=json.loads(json.dumps(reg));bad["collaborators"][0][key]=val
    (p/"data/intellectual-network.json").write_text(json.dumps(bad))
    res=subprocess.run(["node",str(p/"scripts/generate_intellectual_network.mjs")],capture_output=True)
    assert res.returncode!=0,key
   out["unsafe_profile_inputs"]="Rejected"
  browser.close()
finally:server.shutdown();server.server_close()
print(json.dumps(out,indent=2))
