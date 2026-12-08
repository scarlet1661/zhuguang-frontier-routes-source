"""Review the second formed tread at the original K-01 camera positions."""
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from review import font, lab, meshes, out as original

revision = original.parent / "ribs-r2"
boards = revision / "review"
boards.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(lab/"Tools/Exterior748"))
from grey import raster


def grey_views():
    tread = "part_02313"
    old = meshes([tread], original)
    new = meshes([tread], revision)
    covers = meshes(["part_01942","part_01947",*[f"part_{i:05d}" for i in (1943,1944,1945,1946,1948,1949,1950,1951)]], original)
    assembled = np.concatenate((new[0],covers[0])), [*new[1],*covers[1]]
    views = [
        ("原样段　五根细筋",old,[-419,22,1.72],[.68,.20,.75],61),
        ("第二版　三根宽筋",new,[-419,22,1.72],[.68,.20,.75],61),
        ("第二版　从盖板看两侧踏面",assembled,[-410,0,1.72],[.28,1,1.38],183),
        ("第二版　斜看压筋收头",new,[-419,22,1.72],[.85,.94,.37],47),
    ]
    page=Image.new("RGB",(1280,710),"#1c2023")
    label=ImageDraw.Draw(page)
    for i,(title,(triangles,shades),origin,direction,span) in enumerate(views):
        x,y=(i%2)*640,(i//2)*355
        render=raster(triangles,shades,np.asarray(origin),direction,span,634,315)
        page.paste(render,(x+3,y+37))
        label.text((x+14,y+5),title,font=font(20),fill="white")
    page.save(boards/"tread-grey.jpg",quality=95,subsampling=0)


def projector(eye, yaw, pitch):
    pitch,yaw=np.radians([pitch,yaw])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    up=np.cross(forward,right)
    focal=640/math.tan(math.radians(38))
    def pixel(point):
        delta=np.array(point)-eye
        return np.array([640,360])+np.array([delta@right,-delta@up])*focal/(delta@forward)
    return pixel


def side_by_side(imgs, title, box=None):
    if box is not None:
        imgs=[im.crop(box) for im in imgs]
    w,h=imgs[0].size
    board=Image.new("RGB",(2*w+2,h+40),"#1c2023")
    label=ImageDraw.Draw(board)
    for i,(frame,variant) in enumerate(zip(imgs,("原样段","第二版"),strict=True)):
        x=i*(w+2)
        board.paste(frame,(x,40))
        label.text((x+12,5),variant+"　·　"+title,font=font(20),fill="white")
    return board


def shipping_views():
    old=original/"shipping/after/720"
    new=revision/"shipping/720"
    receipts=[json.loads((p/"captures.json").read_bytes()) for p in (old,new)]
    assert len({r["observerSHA256"] for r in receipts})==len({r["seedSHA256"] for r in receipts})==1
    geo=json.loads((revision/"geometry.json").read_bytes())
    evidence={}
    for shot,title,eye,yaw,pitch in (
        ("cargo-entry","通道入口",[222,-24,160],176.744979,-2.438480),
        ("deck-walk","走近低头",[-220,44,160],math.degrees(math.atan2(-44,-205)),
         math.degrees(math.atan2(1.72-160,math.hypot(205,44))))):
        images=[]
        for folder,receipt in zip((old,new),receipts,strict=True):
            source=folder/(shot+".png")
            assert receipt["images"][source.name]==hashlib.sha256(source.read_bytes()).hexdigest()
            with Image.open(source) as im:
                assert im.size==(1280,720)
                images.append(im.convert("RGB"))
        side_by_side(images,title+"　720p").save(boards/(shot+"-full.png"),optimize=True)
        project=projector(eye,yaw,pitch)
        mask=Image.new("L",(1280,720))
        draw=ImageDraw.Draw(mask)
        widths=[]
        for x in geo["centresX"]:
            for y in geo["centresY"]:
                corners=[tuple(project((x+dx,y+dy,1.72)).round()) for dx,dy in
                         ((-13,-14),(13,-14),(13,14),(-13,14))]
                draw.polygon(corners,fill=255)
                # Width measured perpendicular to the image of the elongated crest.
                line=project((x,y+5,1.72))-project((x,y-5,1.72))
                perpendicular=np.array([line[1],-line[0]])/np.linalg.norm(line)
                widths.append([round(abs(float((project((x+w/2,y,1.72))-project((x-w/2,y,1.72)))@perpendicular)),2)
                               for w in (2.84,6.9)])
        rect=mask.getbbox()
        assert rect
        px=32 if shot=="deck-walk" else 58
        py=36 if shot=="deck-walk" else 46
        cx=(rect[0]+rect[2])//2
        cy=(rect[1]+rect[3])//2
        w=max(370,rect[2]-rect[0]+2*px)
        h=max(170,rect[3]-rect[1]+2*py)
        box=(max(0,cx-w//2),max(0,cy-h//2),min(1280,cx+(w+1)//2),min(720,cy+(h+1)//2))
        side_by_side(images,title+"　原像素裁切",box).save(boards/(shot+"-detail.png"),optimize=True)
        left,right=[np.asarray(im,dtype=np.int16) for im in images]
        change=np.abs(right-left).max(axis=2)
        area=np.asarray(mask)>0
        evidence[shot]=dict(rawBefore=receipts[0]["images"][shot+".png"],rawAfter=receipts[1]["images"][shot+".png"],
                            projectedGroupBounds=rect,crop=box,pixelsAcrossNominalRib=widths,
                            projectedAreaPx=int(area.sum()),insideDeltaAtLeast8=int((change[area]>=8).sum()),
                            insideDeltaAtLeast16=int((change[area]>=16).sum()),
                            medianMaxRGBDeltaInside=float(np.median(change[area])))
    (boards/"comparison.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    print(json.dumps(evidence,ensure_ascii=False),flush=True)


if __name__=="__main__":
    if sys.argv[1]=="grey":
        grey_views()
    else:
        shipping_views()
