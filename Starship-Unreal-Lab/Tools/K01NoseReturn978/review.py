"""Prepare the player's exact grey-model crop and the two boarding-camera comparisons."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01NoseSkid976.review import font, panel, read
from K01NoseFold977.review import project
from Workflow.shared_markdown import insert_before

evidence = here.parents[1] / "Automation/Evidence"
out = evidence / here.name
old = evidence / "K01NoseFold977"
review = out / "review"
labels = ("MAIN977 · 改前", "MAIN978 · 下沿内折")

def clay():
    files = [d/"review/clay-separate.png" for d in (old,out)]
    panel(review/"fold-grey.png", [(l,p,(46,106,451,233)) for l,p in zip(labels,files)], 480)
    panel(review/"clay-views.jpg", [(l,review/("clay-"+s+".png"),None) for l,s in
          (("斜侧","side"),("船底方向","under"),("护板拆视","separate"))],360)

def full_pair(pics,*,titles=labels,destination=review/"boarding-full.jpg"):
    with Image.open(pics[0]) as frame:
        size=(1056, round(1056*frame.height/frame.width))
    w,h=size
    board=Image.new("RGB",(w,2*(h+35)),(24,31,34))
    draw=ImageDraw.Draw(board)
    for j,(l,p) in enumerate(zip(titles,pics)):
        y=j*(h+35)
        draw.text((10,y+4),l,font=font,fill="white")
        with Image.open(p) as frame:
            board.paste(frame.convert("RGB").resize(size,Image.Resampling.LANCZOS),(0,y+35))
    board.save(destination,quality=95)

def shipping():
    mount=read(out/"selected-assets.json")
    base,sel=map(Path,(mount["base"],mount["directory"]))
    key="SM_K01_ForwardShell829"
    model=read(out/"model/manifest.json")["parts"][key]
    assert read(sel/"recipe.json")["rows"][key]["sha256"]==model["sha256"]
    assert read(sel/"create.json")==read(sel/"reopen.json")
    section=model["sectionAt953"][1]
    stats={}
    for h in (720,1080):
        folders=[d/"shipping"/s.name/str(h) for d,s in ((old,base),(out,sel))]
        for d in folders:
            phase=read(d/"phase-110.json")
            assert phase["actualPackagedClient"] and phase["passed"] and not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
        reports=[read(d/"captures.json") for d in folders]
        assert reports[0]["clientSha256"]==reports[1]["clientSha256"]
        a,b=[next(s for s in r["samples"] if s["file"]=="haven-glass.png") for r in reports]
        assert all(a[k]==b[k] for k in ("camera","rotation","fov","exposure","meshParts","vpWidth","vpHeight"))
        pics=[d/"haven-glass.png" for d in folders]
        points=[project(section[k],b) for k in ("worldBefore","worldAfter")]
        with Image.open(pics[0]) as left, Image.open(pics[1]) as right:
            x,y,u,v=(round(i*h/1080) for i in (1360,623,1545,708))
            changes=np.abs(np.array(left.convert("RGB").crop((x,y,u,v)),int)-np.array(right.convert("RGB").crop((x,y,u,v)),int)).max(2)
        stats[h]=dict(stationProjected=[np.round(p,2).tolist() for p in points],cropPixelsOver8=int(np.sum(changes>8)))
        assert stats[h]["cropPixelsOver8"]>0
        if h==1080:
            panel(review/"nose-pair.png", [(l,p,(1280,534,1575,733)) for l,p in zip(labels,pics)],460)
            full_pair(pics)
    (review/"verification.json").write_text(json.dumps(dict(captures=stats,sectionAt953=section,
          source=base.name,selected=sel.name),ensure_ascii=False,indent=2),encoding="utf-8")
    if "--record" in sys.argv:
        assert Path(read(out/"playable.json")["launcher"]).is_file()
        insert_before(evidence.parents[2]/"Starship-Interior/docs/并行开发.md","## MAIN977 ·",
            "## MAIN978 · 红隼机鼻护板下沿内折（隔离）\n\n"
            "- 两舷护板沿中段收向腹板。X 953 cm 处折面从外挑 6.70 cm 改为内收 4.35 cm，斜面实宽 11.00 cm。\n"
            "- 登船侧同机位、同曝光普通 Shipping 720p / 1080p，改前复用 MAIN977。玩家截图对应的灰模局部、三向灰模、登船侧原幅与局部见 Automation/Evidence/K01NoseReturn978/review。",
            identity="## MAIN978 ·")
    print(stats)

if __name__=="__main__":
    clay()
    if "--clay-only" not in sys.argv:
        shipping()
