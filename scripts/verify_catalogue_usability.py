"""Catalogue usability regression, against the isolated public build."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"qa";OUT.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT/"public-build")))
Thread(target=server.serve_forever,daemon=True).start()
origin=f"http://127.0.0.1:{server.server_port}"
reg=json.load(open(ROOT/"data/publications.json"))["publications"]
results=[]
with sync_playwright() as p:
 browser=p.chromium.launch(args=["--no-sandbox"])
 for device,(w,h) in {"desktop":(1440,900),"desktop-small":(1280,720),"tablet":(768,1024),"mobile":(390,844)}.items():
  page=browser.new_page(viewport={"width":w,"height":h})
  page.goto(origin+"/insights/publications/")
  page.locator('#catalogue-controls[data-ready="true"]').wait_for()
  page.evaluate("document.fonts.ready")
  def visible():return page.locator(".catalogue-record:visible")
  def position():return visible().first.locator("h2").bounding_box()
  def count():return page.locator("#catalogue-count").inner_text()
  assert visible().count()==len(reg)
  initial=position()
  assert initial["y"]+initial["height"]<=h,(device,initial)
  assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
  assert page.locator("#catalogue-count").get_attribute("aria-live")=="polite"
  assert page.locator("#catalogue-more").evaluate("(e)=>e.open")== (device!="mobile")
  page.locator("#q").focus()
  y=page.evaluate("scrollY")
  page.locator("#q").fill("Changing Economics of Electricity")
  assert visible().count()==1 and visible().first.get_attribute("id")=="publication-power-sector-ai-changing-economics-electricity"
  assert count().startswith("1 of ")
  found=position()
  assert found["y"]+found["height"]<=h
  assert page.locator("#q").evaluate("(e)=>e===document.activeElement")
  assert page.evaluate("scrollY")==y
  page.screenshot(path=str(OUT/f"catalogue-search-{device}.png"),animations="disabled")
  page.locator("#q").fill("zzzz-no-matching-publication")
  assert visible().count()==0 and page.locator("#catalogue-empty").is_visible()
  assert count().startswith("0 of ") and page.locator("#q").evaluate("(e)=>e===document.activeElement")
  page.locator("button[type=reset]").click()
  page.wait_for_function("document.querySelectorAll('.catalogue-record:not([hidden])').length==="+str(len(reg)))
  assert page.locator("#q").input_value()==""
  page.locator("#type").select_option("institutional_report")
  if device=="mobile":
   page.locator("#catalogue-more summary").focus();page.keyboard.press("Enter")
   assert page.locator("#catalogue-more").evaluate("(e)=>e.open")
  page.locator("#industry").select_option("Automotive")
  expected=[x for x in reg if x["type"]=="institutional_report" and "Automotive" in x["industries"]]
  assert visible().count()==len(expected) and "1 active" in page.locator("#catalogue-active-filters").inner_text()
  if device=="mobile":
   page.locator("#catalogue-more summary").click()
   assert not page.locator("#catalogue-more").evaluate("(e)=>e.open")
  page.locator("button[type=reset]").click()
  page.wait_for_function("document.querySelectorAll('.catalogue-record:not([hidden])').length==="+str(len(reg)))
  assert page.locator("#catalogue-active-filters").inner_text()==""
  page.goto(origin+"/insights/publications/?type=institutional_report&industry=Banking")
  page.locator('#catalogue-controls[data-ready="true"]').wait_for()
  assert visible().count()==sum(x["type"]=="institutional_report" and "Banking" in x["industries"] for x in reg)
  assert "1 active" in page.locator("#catalogue-active-filters").inner_text()
  assert page.locator("#catalogue-context").is_visible()
  results.append({"device":device,"viewport":[w,h],"initial_title_y":round(initial["y"]),"search_title_y":round(found["y"]),"search_title_bottom":round(found["y"]+found["height"]),"search_filter_clear_zero_focus_and_deep_link":"PASS"})
  page.close()
 browser.close()
server.shutdown()
(OUT/"catalogue-usability-results.json").write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
