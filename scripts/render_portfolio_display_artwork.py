"""Render website-only portfolio artwork from checked-in SVGs; never modify approved artifacts."""
from pathlib import Path
import hashlib, io, json, re, subprocess
import cairosvg
from PIL import Image, ImageFont
ROOT=Path(__file__).resolve().parents[1]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
out={}
for svg in sorted((ROOT/"insights/research").glob("*/portfolio-cover.svg")):
    # Check title/subtitle lines against actual installed fonts before rendering.
    text=svg.read_text()
    for family,size,lines in [("Noto Serif",42,re.findall(r'<text x="27" y="(?:207|269|331)">(.*?)</text>',text)),("Lato",21,re.findall(r'<text x="27" y="(?:397|426|455)">(.*?)</text>',text))]:
        fontpath=subprocess.check_output(["fc-match","-f","%{file}",family],text=True)
        font=ImageFont.truetype(fontpath,size)
        for line in lines:
            assert font.getlength(line)<=626, (svg,line,font.getlength(line))
    image=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.read_bytes(),output_width=680,output_height=896))).convert("RGB")
    assert image.size==(680,896)
    dest=svg.with_suffix(".jpg")
    image.save(dest,quality=95,optimize=True,subsampling=0)
    out[dest.relative_to(ROOT).as_posix()]={"sha256":sha(dest),"svg_sha256":sha(svg),"approved_cover_sha256":sha(svg.with_name("cover.jpg")),"width":680,"height":896,"purpose":"website portfolio presentation only"}
(ROOT/"docs/portfolio-display-artwork.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out,indent=2))
