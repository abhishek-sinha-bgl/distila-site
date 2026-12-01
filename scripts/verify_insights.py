"""Validate the Insights migration before merging to production. Run from the repo root."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import hashlib, json, sys, xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "insights/research/reimagining-job-roles-and-families/report.pdf"
EXPECTED = "d58d9fd6ac561f9d9dcc77415f62c22b17e11105527abd74a73fa1448fe6490c"
errors = []
if not PDF.is_file():
    errors.append("Approved report PDF is missing")
elif hashlib.sha256(PDF.read_bytes()).hexdigest() != EXPECTED:
    errors.append("Report PDF SHA-256 differs from the approved publication candidate")
def file_for(route):
    p = ROOT / unquote(route).lstrip("/")
    return p / "index.html" if p.is_dir() or route.endswith("/") else p
redirects = json.loads((ROOT / "vercel.json").read_text())["redirects"]
old = [r for r in redirects if r["source"].startswith("/blog")]
if len(old) != 39:
    errors.append("Unexpected legacy Insights redirect count")
for r in old:
    if not r.get("permanent") or not file_for(r["destination"]).is_file():
        errors.append("Invalid redirect: " + str(r))
if (ROOT / "blog").exists():
    errors.append("Old blog directory still present")
urls = [x.text for x in ET.parse(ROOT / "sitemap.xml").iter() if x.tag.endswith("}loc")]
if len(urls) != len(set(urls)):
    errors.append("Duplicate sitemap URL")
for url in urls:
    path = urlsplit(url).path
    if path.startswith("/blog") or not file_for(path).is_file():
        errors.append("Invalid sitemap URL: " + url)
class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ("href", "src", "poster"):
            v = a.get(k)
            if not v or v.startswith(("#", "mailto:", "data:", "javascript:", "//")):
                continue
            url = urlsplit(v)
            if url.netloc and url.netloc != "epistamate.com":
                continue
            if url.scheme and url.scheme not in ("http", "https"):
                continue
            path = url.path
            if not path:
                continue
            if not path.startswith("/"):
                target = (self.path.parent / unquote(path)).resolve()
                if target.is_dir():
                    target /= "index.html"
            else:
                target = file_for(path)
            if path.startswith("/blog"):
                errors.append(f"{self.path.relative_to(ROOT)}: obsolete URL {v}")
            elif not target.is_file() and not path.startswith("/api/"):
                errors.append(f"{self.path.relative_to(ROOT)}: missing link target {v}")
for p in (ROOT / "insights").rglob("*.html"):
    parser = Links(p)
    parser.feed(p.read_text(encoding="utf-8"))
if errors:
    print("\n".join(sorted(set(errors))))
    sys.exit(1)
print("Insights migration and report integrity checks passed.")
