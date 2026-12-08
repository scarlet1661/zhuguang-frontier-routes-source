"""Compare the original Shipping frames and verify the single runtime mesh change."""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from Workflow.shared_markdown import insert_before

ev=here.parents[1]/"Automation/Evidence"
out=ev/here.name
review=out/"review"
reference=ev/"K01Nozzle975"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)

def read(p):
    return json.loads(p.read_bytes())

def panel(name,items,width):
    tiles=[]
    for label,path,box in items:
        with Image.open(path) as s:
            p=s.convert("RGB")
        if box:
            p=p.crop(box)
        tiles.append((label,p.resize((width,round(width*p.height/p.width)),Image.Resampling.LANCZOS)))
    surface=Image.new("RGB",((width+5)*len(tiles)-5,max(im.height for _,im in tiles)+37),(24,31,34))
    d=ImageDraw.Draw(surface)
    for i,(label,im) in enumerate(tiles):
        x=(width+5)*i
        surface.paste(im,(x,37))
        d.text((x+10,4),label,font=font,fill=(244,242,235))
    surface.save(review/name)

def main():
    new=Path(read(out/"selected-assets.json")["directory"])
    base=Path(read(out/"selected-assets.json")["base"])
    assert read(new/"create.json")==read(new/"reopen.json")
    geometry=read(out/"model/manifest.json")["parts"]["SM_K01_ForwardShell829"]
    stats={}
    for height in (720,1080):
        dirs=[reference/"stern"/base.name/str(height),out/"shipping"/new.name/str(height)]
        events=[read(d/"phase-110.json") for d in dirs]
        assert all(e["passed"] and e["actualPackagedClient"] and not any(e[t] for t in ("osInput","nativeWindow","personalSaveAccessed")) for e in events)
        reports=[read(d/"captures.json") for d in dirs]
        assert reports[0]["clientSha256"]==reports[1]["clientSha256"]
        a,b=[next(s for s in r["samples"] if s["file"]=="haven-glass.png") for r in reports]
        assert all(a[k]==b[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight"))
        assert b["meshParts"]==dict(a["meshParts"],forward=dict(a["meshParts"]["forward"],triangles=geometry["triangles"]))
        images=[d/"haven-glass.png" for d in dirs]
        diff=np.max(np.abs(np.asarray(Image.open(images[1]).convert("RGB"),int)-np.asarray(Image.open(images[0]).convert("RGB"),int)),axis=2)
        x,y,u,v=(round(i*height/1080) for i in (1360,623,1545,708))
        roi=diff[y:v,x:u]
        stats[str(height)]=dict(above8=int((roi>8).sum()),above16=int((roi>16).sum()),frame=b["file"],camera=b["camera"],exposure=b["exposure"])
        assert stats[str(height)]["above8"]>20
        if height==1080:
            for nm,box,width in [("boarding-full.jpg",None,790),("nose-pair.png",(1260,515,1605,758),500)]:
                panel(nm,[(label,path,box) for label,path in zip(("MAIN975 · 改前","MAIN976 · 一体折边"),images)],width)
    panel("clay-views.jpg",[(t,review/("clay-"+f+".png"),None) for t,f in
          [("斜侧 · 带船壳","side"),("下视 · 翻边","under"),("拆件 · 护板下缘","separate")]],364)
    (review/"verification.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding="utf8")
    print(stats)
    if "--record" in sys.argv:
        assert Path(read(out/"playable.json")["launcher"]).is_file()
        insert_before(ev.parents[2]/"Starship-Interior/docs/并行开发.md","## MAIN975 ·",
            "## MAIN976 · 红隼机鼻下护板 A 一体折边（隔离）\n\n"
            "- 在 MAIN975 挂载上重出前壳私有网格，沿用现装九槽。两舷石墨护板下缘折回船底，每侧长 205 cm、两处沉头位。\n"
            "- 普通 Shipping 登船侧 720p 与 1080p 对照复用 MAIN975 原帧。整船、局部、三向灰模及复核在 Automation/Evidence/K01NoseSkid976/review，隔离入口在同级 playable.json。",
            identity="## MAIN976 ·")

if __name__=="__main__":
    main()
