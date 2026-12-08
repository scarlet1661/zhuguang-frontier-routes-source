"""Compare the two recorded Shipping cameras with the selected design crop."""
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

e=Path(__file__).resolve().parents[2]/"Automation/Evidence"
out=e/"K01HullSkin951/review"
out.mkdir(parents=True,exist_ok=True)
concept=Path.home()/".codex/generated_images/01a147cd-16e2-7792-aa7f-c2d6f0243b2b/exec-0dd66cfe-a6d6-4612-8454-ccf3e7b0c74a.png"
read=lambda p:json.loads(p.read_bytes())
revs=(950,951)
frames,cameras={},{}
for n in revs:
    case=e/f"K01HullSkin{n}"
    folder=case/"shipping"/Path(read(case/"selected-assets.json")["directory"]).name/"1080"
    record=read(folder/"captures.json")
    for shot in ("haven-glass.png","stern-whole.png"):
        path=folder/shot
        assert hashlib.sha256(path.read_bytes()).hexdigest()==record["images"][shot]
        s=next(s for s in record["samples"] if s["file"]==shot)
        cameras[n,shot]=[s[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight")]
        frames[n,shot]=Image.open(path).convert("RGB")
for shot in ("haven-glass.png","stern-whole.png"):
    assert cameras[950,shot]==cameras[951,shot]

font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
def board(name,rows):
    width=max(im.width for _,im in rows)
    sheet=Image.new("RGB",(width,sum(im.height+38 for _,im in rows)),(25,31,33))
    pen=ImageDraw.Draw(sheet)
    y=0
    for text,im in rows:
        pen.text((13,y+4),text,font=font,fill="white")
        sheet.paste(im,(0,y+38))
        y+=im.height+38
    sheet.save(out/name)

def scaled(pic,rect,dim):
    return pic.crop(rect).resize(dim,Image.Resampling.LANCZOS)

ref=Image.open(concept).convert("RGB").resize((900,436),Image.Resampling.LANCZOS)
close=[scaled(frames[n,"haven-glass.png"],(837,429,1287,647),(900,436)) for n in revs]
# Give the joint a larger fraction of each row, retaining the hatch, jamb, and lettering for orientation.
strip=(210,58,825,231)
board("choice-and-captures.png",[("A  /  选定的设计图",ref.crop(strip)),
        ("MAIN950  /  改前实拍",close[0].crop(strip)),("MAIN951  /  改后实拍",close[1].crop(strip))])
close[1].save(out/"boarding-detail.png")
board("boarding-whole.png",[(f"MAIN{n}  /  "+("改前" if n==950 else "改后")+"  ·  登船侧实拍",
        scaled(frames[n,"haven-glass.png"],(273,285,1647,827),(960,379))) for n in revs])
board("clay.png",[(name,Image.open(out/source).convert("RGB")) for name,source in
                   [("侧视  /  模型灰模","grey-side.png"),("前端斜视  /  模型灰模","grey-end.png")]])
print(out)
