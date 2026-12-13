"""Website-only artwork harmonisation. Approved covers and PDF bytes remain immutable."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,re,datetime,subprocess,io,sys
from collections import Counter
import cairosvg
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
reg=json.loads((ROOT/"data/publications.json").read_text())
raster={'ai-automotive-engineering-manufacturing':690,'ai-evolving-telecommunications-business':690,'oil-and-gas-engineering-innovation-and-ai':710,'reimagining-job-roles-and-families':730}
font=ImageFont.truetype(subprocess.check_output(["fc-match","-f","%{file}","Lato"],text=True),17)
bold=ImageFont.truetype(subprocess.check_output(["fc-match","-f","%{file}","Lato:style=Bold"],text=True),19)
manifest_path=ROOT/"docs/portfolio-display-artwork.json"
manifest=json.loads(manifest_path.read_text()) if "--raster-only" in sys.argv else {}
for p in reg["publications"]:
 if p["type"]!="institutional_report":continue
 slug=p["id"]; folder=ROOT/"insights/research"/slug
 original=folder/"cover.jpg";dest=folder/"portfolio-cover.jpg";svg=folder/"portfolio-cover.svg"
 date=datetime.date.fromisoformat(p["date"]).strftime("%B %Y")
 if "--raster-only" in sys.argv and slug not in raster:continue
 if slug in raster:
  im=Image.open(original).convert("RGB");assert im.size==(680,896)
  # Sample actual dominant interior background, never an edge pixel.
  bg=Counter(im.crop((12,12,668,44)).getdata()).most_common(1)[0][0]
  # Raster sources have a one-pixel pale edge. Extend the full-coverage field.
  draw=ImageDraw.Draw(im)
  for box in [(0,0,679,3),(0,892,679,895),(0,0,3,895),(676,0,679,895)]:
   draw.rectangle(box,fill=bg)
  # Replace the entire lower attribution region. Feather across empty field only.
  start=raster[slug]
  for y in range(start,start+8):
   alpha=(y-start+1)/8
   for x in range(4,676):
    old=im.getpixel((x,y))
    im.putpixel((x,y),tuple(round(a*(1-alpha)+b*alpha) for a,b in zip(old,bg)))
  draw.rectangle((0,start+8,679,895),fill=bg)
  draw.text((27,744),date,font=font,fill="#F5F3ED")
  draw.text((27,776),"Research report",font=font,fill="#F5F3ED")
  if slug=="reimagining-job-roles-and-families":
   # Original masthead occupies y=59–71; remove the whole region and JPEG halo.
   # The first title line begins at y=158. Keep its geometry untouched.
   draw.rectangle((12,38,668,120),fill=bg)
   draw.text((27,55),"EPISTAMATE RESEARCH",font=bold,fill="#F5F3ED")
  record={"source_path":str(original.relative_to(ROOT)),"source_sha256":sha(original),"method":"legacy website cover: full masthead (job roles), lower attribution and pale edge correction; title, motif and illustration retained","background_rgb":list(bg)}
 else:
  text=svg.read_text()
  # Both accepted web SVGs already provide exact title geometry and domain motif.
  text=re.sub(r'<g font-size="17"><text x="27" y="744">Abhishek Sinha</text><text x="27" y="776">[^<]+</text><text x="27" y="808">Research report</text></g>',f'<g font-size="17"><text x="27" y="744">{date}</text><text x="27" y="776">Research report</text></g>',text)
  assert "Abhishek Sinha" not in text and date in text
  svg.write_text(text)
  im=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=text.encode(),output_width=680,output_height=896))).convert("RGB")
  record={"source_path":str(svg.relative_to(ROOT)),"source_sha256":sha(svg),"svg_sha256":sha(svg),"method":"accepted dedicated website vector composition; attribution and date revised"}
 assert im.size==(680,896)
 im.save(dest,quality=93,optimize=True,subsampling=0)
 manifest[str(dest.relative_to(ROOT))]={"sha256":sha(dest),"approved_cover_sha256":sha(original),"width":680,"height":896,"purpose":"website portfolio presentation only","publication_month":date,**record}
(ROOT/"docs/portfolio-display-artwork.json").write_text(json.dumps(manifest,indent=2)+"\n")
print(json.dumps({k:{"sha256":v["sha256"],"size":(ROOT/k).stat().st_size} for k,v in manifest.items()},indent=2))

