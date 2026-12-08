"""Produce review plates from recorded, hash-checked Shipping frames without grading."""
from pathlib import Path
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from trial import FRONT, OUT, game, read, sha, write

REVIEW=OUT/"review"
VIEWS={
    "front-after":("door","船首斜看"),
    "rear-after":("door","船尾斜看"),
    "aft":("details","左舷后货门"),
    "boarding":("closed","离泊收门 · 右舷外气闸"),
    "vestibule":("closed","气闸内门合拢边"),
    "nose":("details","停靠 · 前起落架舱门"),
    "main-gear":("details","停靠 · 左主起落架舱门"),
    "upper-edge":("edges","离泊收门 · 外气闸上沿"),
    "right-gear":("edges","离泊收门 · 右主起落架舱门"),
}
PLATES={
    "cargo":("后货门","rear-after","aft"),
    "airlock":("气闸","upper-edge","vestibule"),
    "undercarriage":("起落架舱门","main-gear","right-gear"),
}


def pair(view,height):
    section,_=VIEWS[view]
    file=view+".png"
    frames=[]
    receipts=[]
    for side in ("before","after"):
        root=OUT/"shipping"/side/str(height)/section
        if not (root/"captures.json").is_file():raise FileNotFoundError(root/"captures.json")
        receipt=read(root/"captures.json")
        path=root/file
        assert sha(path)==receipt["images"][file]
        assert receipt["ordinaryClient"] and not receipt["safety"]["windows"]
        with Image.open(path) as im:
            assert im.size==(height*16//9,height)
            frames.append(im.convert("RGB"))
        receipts.append((path,receipt))
    p,b=receipts[0]
    q,a=receipts[1]
    assert all(b[k]==a[k] for k in ("seedSHA256","clientSHA256","cameras"))
    assert a["loadedContentFiles"]==read(OUT/"bundle/files.json")
    if section=="door":
        assert b["loadedContentFiles"]==read(FRONT/"finish/bundle/files.json")
    else:
        for expected,photo in ((0,p),(9,q)):
            d=read(photo.parent/"phase-108.json")["presentationMetrics"]
            assert d["coatedMeshes"]==expected and d["cameraOnly"] and len(d["materials"])==9
    return frames,dict(before=str(p),after=str(q),beforeSHA256=b["images"][file],
                       afterSHA256=a["images"][file],camera=a["cameras"][file])


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size)


def render_plate(key,title,first,second):
    board=Image.new("RGB",(1472,964),"#161d22")
    draw=ImageDraw.Draw(board)
    draw.text((22,12),"雪鸮 C-03  /  "+title,font=font(31),fill="#f4f4ef")
    draw.text((22,59),"改前",font=font(22),fill="#d5dbde")
    draw.text((745,59),"试漆",font=font(22),fill="#efcb9a")
    for i,view in enumerate((first,second)):
        frames,_=pair(view,1080)
        top=108+432*i
        for j,im in enumerate(frames):
            board.paste(im.resize((710,399),Image.Resampling.LANCZOS),(22+j*723,top))
        draw.text((22,top+400),VIEWS[view][1],font=font(17),fill="#c9d2d7")
    board.save(REVIEW/(key+"-shipping.png"))

def contact_crops():
    # Native pixels from recorded 1080p frames. Centres follow the projected physical closing edges.
    crops=[
        ("aft","后货门下折边",(708,747,1348,911)),
        ("upper-edge","外气闸上沿",(646,246,1286,410)),
        ("vestibule","内门闭合边",(886,152,1526,316)),
    ]
    board=Image.new("RGB",(1332,744),"#161d22")
    pen=ImageDraw.Draw(board)
    pen.text((18,10),"闭合边  /  1080p 实拍原像素裁切",font=font(30),fill="#f4f4ef")
    pen.text((20,57),"改前",font=font(21),fill="#d5dbde")
    pen.text((672,57),"试漆",font=font(21),fill="#efcb9a")
    for i,(name,label,box) in enumerate(crops):
        top=111+i*206
        pen.text((20,top-24),label,font=font(16),fill="#ccd3d9")
        frames,_=pair(name,1080)
        for j,picture in enumerate(frames):
            board.paste(picture.crop(box),(20+j*652,top))
    board.save(REVIEW/"contact-shipping.png")


def main():
    REVIEW.mkdir(exist_ok=True,parents=True)
    data={}
    lines=["# 雪鸮门扇漆面实拍","",
           "改前已包含 MAIN749 前货门试漆。每对使用同一独立测试档、相机、分辨率和原有曝光。整船沿用 MAIN748 桌面版可执行文件。近景使用只调整检查相机的 Shipping 构建。停靠时气闸自动打开，闭合图取自相同泊位坐标的离泊测试档，由游戏自身收门。","",
           "| 机位 | 分辨率 | 改前 | 改后 |","|---|---|---|---|"]
    for name,(_,label) in VIEWS.items():
        rows={}
        for height in (720,1080):
            frames,item=pair(name,height)
            a,b=[np.asarray(f,dtype=np.int16) for f in frames]
            d=np.max(np.abs(a-b),axis=2)
            item["changedMoreThan5"]=int(np.count_nonzero(d>5))
            rows[str(height)]=item
            paths=[Path(os.path.relpath(item[k],REVIEW)).as_posix() for k in ("before","after")]
            lines.append(f"| {label} | {height}p | [原图]({paths[0]}) | [原图]({paths[1]}) |")
        data[name]=rows
    for key,(title,first,second) in PLATES.items():render_plate(key,title,first,second)
    contact_crops()
    write(REVIEW/"frames.json",data)
    (REVIEW/"原始实拍.md").write_bytes(("\n".join(lines)+"\n").encode("utf-8"))


if __name__=="__main__":main()
