"""Render web artwork directly from the approved report. Requires PyMuPDF, Pillow and fonts."""
from pathlib import Path
import hashlib, subprocess, base64, json
import fitz
from PIL import Image, ImageDraw, ImageFont
root = Path(__file__).resolve().parents[1]
folder = root / "insights/research/reimagining-job-roles-and-families"
pdf = folder / "report.pdf"
assert hashlib.sha256(pdf.read_bytes()).hexdigest() == "d58d9fd6ac561f9d9dcc77415f62c22b17e11105527abd74a73fa1448fe6490c"
with fitz.open(pdf) as doc:
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(2,2), clip=fitz.Rect(56.7,53.9,538.55,688.75), alpha=False)
    cover = Image.frombytes("RGB", (pix.width,pix.height), pix.samples)
cover.thumbnail((680,900), Image.Resampling.LANCZOS)
cover.save(folder / "cover.jpg", quality=94, optimize=True)
def font(family, size):
    p = subprocess.check_output(["fc-match","-f","%{file}",family], text=True)
    return ImageFont.truetype(p,size)
image = Image.new("RGB",(1200,630),"#f5f2eb")
d = ImageDraw.Draw(image)
d.rectangle((0,0,13,630),fill="#183e39")
d.text((55,48),"EPISTAMATE  /  RESEARCH & INSIGHTS",font=font("Lato:style=Bold",24),fill="#365c55")
for y,line in zip((125,197,269),("Reimagining job roles","and families in","the AI age")):
    d.text((55,y),line,font=font("Noto Serif:style=Regular",51),fill="#183e39")
for y,line in zip((368,404),("Enterprise possibilities, professional","capability and the economics of contribution")):
    d.text((58,y),line,font=font("Lato",25),fill="#365c55")
d.line((58,474,690,474), fill="#9eb2a8",width=2)
d.text((58,498),"Abhishek Sinha  ·  November 2026",font=font("Lato:style=Bold",23),fill="#183e39")
d.text((58,548),"epistamate.com",font=font("Lato",22),fill="#365c55")
thumb=cover.copy();thumb.thumbnail((410,554),Image.Resampling.LANCZOS)
x,y=1200-55-thumb.width,(630-thumb.height)//2
d.rectangle((x+6,y+8,x+thumb.width+6,y+thumb.height+8),fill="#cbd5cb")
image.paste(thumb,(x,y))
image.save(folder/"social.jpg",quality=94,optimize=True)
for name in ("cover.jpg","social.jpg"):
    f=folder/name; data=f.read_bytes()
    print("ARTFILE "+json.dumps({"name":name,"size":len(data),"sha256":hashlib.sha256(data).hexdigest()}))
    encoded=base64.b64encode(data).decode("ascii")
    for i in range(0,len(encoded),2048): print("ARTDATA "+encoded[i:i+2048])
    print("ARTEND")
