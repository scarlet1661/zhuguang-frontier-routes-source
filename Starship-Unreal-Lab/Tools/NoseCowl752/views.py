"""Compare the released photographs and inspect the real FBX from both cheeks."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from model import ART, LAB, MODEL, OUT, STOCK, fbx, positions, read_faces

sys.path.append(str(LAB/"Tools/Exterior748"))
from grey import raster

VIEW=OUT/"review"
BACKGROUND="#1e252a"
WHITE="#eff2f0"


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size)


def board(tiles, labels, columns, name):
    w,h=tiles[0].size
    gutter=8
    result=Image.new("RGB",(columns*w+(columns+1)*gutter,
                           (len(tiles)+columns-1)//columns*(h+42+gutter)+gutter),BACKGROUND)
    draw=ImageDraw.Draw(result)
    for i,(tile,label) in enumerate(zip(tiles,labels)):
        x=gutter+(i%columns)*(w+gutter)
        y=gutter+(i//columns)*(h+42+gutter)
        result.paste(tile,(x,y+42))
        draw.text((x+7,y+3),label,font=font(21),fill=WHITE)
    result.save(VIEW/name)


def unpack(path,kind):
    faces=read_faces(positions(fbx.read(path)))
    tris=[]
    colors=[]
    for points, normals, _, _, mat in faces:
        if max(points[:,0])<770:
            continue
        for i in range(1,len(points)-1):
            tri=[0,i,i+1]
            tris.append(np.hstack((points[tri]*[1,-1,1],normals[tri]*[1,-1,1])))
            colors.append(66 if kind=="glass" else [200,125,120,88,200][mat])
    return np.array(tris),np.array(colors)


def mesh_views():
    glass=unpack(ART/"staging-p0/fbx/SM_C03_Glass.fbx","glass")
    versions=[unpack(path,"hull") for path in (STOCK,MODEL)]
    cams=[([1.2,-1.1,.85],"左舷前斜"),([1.2,1.1,.85],"右舷前斜"),([1.65,0,1.1],"正前俯视")]
    tiles=[]
    labels=[]
    for direction,label in cams:
        for k,(hull,c) in enumerate(versions):
            tris=np.concatenate((hull,glass[0]))
            colors=np.concatenate((c,glass[1]))
            frame=raster(tris,colors,np.array([1050,0,143]),direction,688,832,440)
            frame=frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT).resize((624,330),Image.Resampling.LANCZOS)
            tiles.append(frame)
            labels.append(label+"　"+("原件" if k==0 else "A 无锁钉鼻罩"))
    board(tiles,labels,2,"mesh-angles.png")


def comparison():
    tiles=[]
    stats={}
    for height in (720,1080):
        files=[OUT/"shipping"/v/str(height)/"door/front-after.png" for v in ("before","after")]
        a,b=[Image.open(f).convert("RGB") for f in files]
        scale=height/720
        box=tuple(round(n*scale) for n in (176,317,425,529))
        capbox=tuple(round(n*scale) for n in (194,375,351,500))
        aa,bb=[np.array(i.crop(capbox),dtype=np.int16) for i in (a,b)]
        diff=np.abs(aa-bb).max(2)
        stats[str(height)]=dict(cropXYXY=box,capROI=capbox,pixelsChangedOver12=int((diff>12).sum()))
        for i in (a,b):
            tiles.append(i.crop(box).resize((498,424),Image.Resampling.LANCZOS))
        if height==720:
            board([x.resize((640,360),Image.Resampling.LANCZOS) for x in (a,b)],
                  ["720p 实拍　原件","720p 实拍　A 无锁钉鼻罩"],2,"ship-pair.png")
    board(tiles,["720p 原件","720p A 无锁钉鼻罩","1080p 原件","1080p A 无锁钉鼻罩"],2,"nose-shipping.png")
    (VIEW/"comparison.json").write_text(json.dumps(stats,indent=2),encoding="utf8")


if __name__=="__main__":
    VIEW.mkdir(parents=True,exist_ok=True)
    for name in sys.argv[1:]:
        {"mesh":mesh_views,"shipping":comparison}[name]()
