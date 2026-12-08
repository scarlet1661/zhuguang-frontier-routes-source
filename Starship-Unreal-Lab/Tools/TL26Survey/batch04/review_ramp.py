"""Pair the two real player views and index the original PNGs and run receipts."""
import math
import os
from pathlib import Path
from urllib.parse import quote

from PIL import Image,ImageDraw,ImageFont
from scope import B3,OUT,read,write,sha
from drive import FOOT,TOE,TRAVEL_ONLY


def image_record(folder,name):
    capture=read(folder/"capture.json")
    run=read(folder/"tl26-run.json")
    filename=name+".png"
    camera=next(s for s in run["images"] if s["file"]==filename)
    path=folder/filename
    assert capture["ordinaryShipping"] and sha(path)==capture["images"][filename]["sha256"]
    return dict(file=str(path),sha256=sha(path),binary=capture["inputs"]["binary"],
                light=run["inspectionLightScale"],camera=camera)


def same_camera(a,b):
    assert a["binary"]==b["binary"] and abs(a["light"]-b["light"])<1e-7
    for key in ("measuredEye","target","forward"):
        assert math.dist(a["camera"][key],b["camera"][key])<.002,key
    assert abs(a["camera"]["hfov"]-b["camera"]["hfov"])<.0001


def plates(name,items):
    h,w=450,800
    board=Image.new("RGB",(w*len(items),h+45),(22,27,30))
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)
    for i,(p,label) in enumerate(items):
        with Image.open(p) as src:
            board.paste(src.convert("RGB").resize((w,h),Image.Resampling.LANCZOS),(w*i,0))
        draw.text((w*i+12,h+7),label,font=font,fill="white")
    board.save(OUT/"review"/(name+".jpg"),quality=95,subsampling=0)


def close():
    (OUT/"review").mkdir(exist_ok=True)
    source=read(OUT/"selection.json")
    runs=read(OUT/"shipping/after/720/tl26-run.json")
    assert len(runs["meshes"])==len(source["after"])==47
    counts=read(OUT/"ramp-sweep.json")
    hinge=read(OUT/"reveal-clearance.json")
    expected=sum(r["poses"] for r in counts["phases"].values())
    assert runs["mechanismFrames"]==expected and runs["drivenMechanisms"]==1
    assert runs["submittedBoxCount"]==86 and runs["matrixReadbackMaxError"]<.01
    assert read(OUT/"after/inspection-plan.json")["boxes"]==read(B3/"after/inspection-plan.json")["boxes"]
    rows={};lines=["# 听澜登船坡道同机位实拍","","| 机位 | 分辨率 | B3 原坡道 | 新坡道 107.5 cm | 新坡道 102.3 cm |",
                   "| --- | --- | --- | --- | --- |"]
    def link(rec):
        path=quote(os.path.relpath(rec["file"],OUT).replace(os.sep,"/"),safe="/.")
        return "[原图]("+path+")"
    for height in (720,1080):
        for key in (FOOT,TOE):
            a=image_record(OUT/"shipping/before"/str(height),key)
            folder=OUT/"shipping/after"/str(height)
            b=image_record(folder,key)
            same_camera(a,b);assert a["sha256"]!=b["sha256"]
            label="坡脚看全梯" if key==FOOT else "落地端近景"
            group=dict(before=a,after=b)
            control=None
            if key==TOE:
                control=image_record(folder,TRAVEL_ONLY)
                same_camera(b,control);assert b["sha256"]!=control["sha256"]
                group["sameMeshOldTravel"]=control
            rows[f"{key}-{height}"]=group
            lines.append(f"| {label} | {height}p | {link(a)} | {link(b)} | {link(control) if control else '—'} |")
            if height==1080:
                plates("foot" if key==FOOT else "toe",[(a["file"],"B3 原坡道 · "+label),(b["file"],"新版坡道 · "+label)])
                if control:
                    plates("travel",[(control["file"],"同一件新坡道 · 行程 102.3 cm"),(b["file"],"同一件新坡道 · 行程 107.5 cm")])
    write(OUT/"originals.json",rows)
    write(OUT/"acceptance.json",dict(isolated=True,desktopInstalled=False,native=read(OUT/"native-reopen.json"),
          collisionBoxes=runs["submittedBoxCount"],nativeMotionFrames=expected,matrixReadbackMaxError=runs["matrixReadbackMaxError"],
          sweep=counts,shippingOriginals="originals.json",originalCamera="TL26Batch04Scope/before/inspection-plan.json",
          newGeometryClear=hinge["addedCrossings"]==0,wholeDoorSweepPassed=counts["fullAssemblyZeroCrossings"],hinge=hinge,
          inspectionGround=dict(collisionTopCm=-205,oldVisibleTopCm=-206,comparisonVisibleTopCm=-205)))
    (OUT/"原图对照.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    print("paired",len(rows),"views and resolutions; driven",expected,"frames, matrix error",runs["matrixReadbackMaxError"])


if __name__=="__main__":
    close()
