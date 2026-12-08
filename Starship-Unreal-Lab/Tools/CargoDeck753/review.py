"""Create the engineering views from actual model triangles and compare intact Shipping frames."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

lab=Path(__file__).resolve().parents[2]
out=lab/"Automation/Evidence/K01CargoDeckStudy/sample"
review=out/"review"
review.mkdir(exist_ok=True)
fontfile="C:/Windows/Fonts/msyh.ttc"
font=lambda size:ImageFont.truetype(fontfile,size)

def meshes(keys, directory=None):
    triangles=[]
    shades=[]
    palette={"mat_0235":158,"mat_0233":150,"mat_0073":156,"mat_0080":181,"mat_0032":168,"mat_0000":89}
    for part in keys:
        with np.load((directory or out)/(part+".npz")) as data:
            coords=data["pts"][data["faces"]]
            normal=np.cross(coords[:,1]-coords[:,0],coords[:,2]-coords[:,0])
            norm=np.linalg.norm(normal,axis=1,keepdims=True)
            keep=norm[:,0]>.000001
            norm=normal/np.maximum(norm,1e-15)
            triangles.append(np.concatenate((coords,np.repeat(norm[:,None,:],3,axis=1)),axis=2)[keep])
            shades.extend(palette[str(data["slots"][i])] for i in data["indices"][keep])
    return np.concatenate(triangles),shades

def grey():
    sys.path.insert(0,str(lab/"Tools/Exterior748"))
    from grey import raster
    keys=list(json.loads((out/"geometry.json").read_bytes())["assets"])
    all_mesh=meshes(keys)
    cover=meshes([f"part_{i:05d}" for i in (1942,1943,1944,1945,1946)])
    views=[
        ("通道踏面与两块盖板",all_mesh,[-480,2,1.65],[.18,1,.96],356),
        ("同一块盖板 · 斜俯",cover,[-350,0,1.20],[.95,.22,1.05],124),
        ("折叠拉手与沉头孔",cover,[-334,12,1.25],[.84,.21,1.05],51),
        ("同一处压筋 · 低角度",all_mesh,[-419,22,1.72],[.67,.29,.44],41)]
    board=Image.new("RGB",(1536,890),"#171b1d")
    pen=ImageDraw.Draw(board)
    for i,(s,(tr,co),center,direction,span) in enumerate(views):
        x=i%2*768
        y=i//2*445
        pic=raster(tr,co,np.asarray(center),direction,span,760,399)
        board.paste(pic,(x+4,y+40))
        pen.text((x+14,y+6),s,font=font(21),fill="#e6e9ed")
    board.save(review/"model-four-views.jpg",quality=95,subsampling=0)

def shipping():
    metrics={}
    for filename,title in (("cargo-entry","货舱通道原机位"),("deck-walk","走近第一块盖板低头"),("sill-down","维修门前回看地面")):
        imgs=[Image.open(out/"shipping"/s/"720"/(filename+".png")).convert("RGB") for s in ("before","after")]
        assert imgs[0].size==imgs[1].size==(1280,720)
        board=Image.new("RGB",(2560,764),"#161b20")
        pen=ImageDraw.Draw(board)
        for k,img in enumerate(imgs):
            board.paste(img,(1280*k,44))
            pen.text((1280*k+13,6),title+"　·　"+("现装" if k==0 else "隔离样段"),font=font(24),fill="white")
        board.save(review/(filename+"-pair.png"),optimize=True)
        if filename=="deck-walk":
            box=(418,218,955,657)
            detail=Image.new("RGB",(1074,482),"#161b20")
            label=ImageDraw.Draw(detail)
            for k,img in enumerate(imgs):
                detail.paste(img.crop(box),(537*k,43))
                label.text((12+537*k,7),("现装" if k==0 else "隔离样段")+"　·　720p 原幅裁切",font=font(19),fill="white")
            detail.save(review/"walk-detail.png",optimize=True)
        a,b=[np.asarray(img).astype(np.int16) for img in imgs]
        diff=np.abs(a-b).max(axis=2)
        y,x=np.nonzero(diff>12)
        metrics[filename]=dict(deltaOver12=int(len(x)),bounds=[int(v) for v in (x.min(),y.min(),x.max(),y.max())] if len(x) else [])
    (review/"pixels.json").write_text(json.dumps(metrics,indent=2),encoding="utf8")

if __name__=="__main__":
    if sys.argv[1]=="grey":grey()
    else:shipping()
