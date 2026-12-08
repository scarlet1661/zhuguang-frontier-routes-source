"""Check Shipping provenance and present three cropped comparisons at their true positions."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01RoofPetals987.client import out,base,ev,prior,game
from K01Spine983.review import pair

def main():
    dest=Path(game.read(out/"selected-assets.json")["directory"])
    assert game.read(dest/"create.json")==game.read(dest/"reopen.json")
    rows=game.read(out/"model/manifest.json")["parts"]
    for name,row in rows.items():
        assert game.digest(out/"model"/row["fbx"])==game.read(dest/"recipe.json")["rows"][name]["sha256"]
    areas={"近侧白盖":(1268,412,1398,494),"右侧舷肩":(1457,470,1551,554),"远侧白盖":(783,271,878,343)}
    review=out/"review";review.mkdir(exist_ok=True)
    sources={};changed={}
    for height in (720,1080):
        dirs=[prior.out/"shipping"/base.name/str(height),out/"shipping"/dest.name/str(height)]
        a,b=[game.read(d/"captures.json") for d in dirs]
        sa,sb=a["samples"][0],b["samples"][0]
        assert a["clientSha256"]==b["clientSha256"]
        assert all(sa[k]==sb[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight","meshParts"))
        assert game.digest(dirs[0]/"crew-seed.json")==game.digest(dirs[1]/"crew-seed.json")
        paths=[d/"roof-service.png" for d in dirs]
        for p,rep in zip(paths,(a,b)):assert game.digest(p)==rep["images"][p.name]
        phase=game.read(dirs[1]/"phase-110.json")
        assert phase["passed"] and phase["actualPackagedClient"] and not phase["personalSaveAccessed"]
        pics=[Image.open(p).convert("RGB") for p in paths]
        diff=np.abs(np.asarray(pics[0],np.int16)-np.asarray(pics[1],np.int16)).max(axis=2)
        changed[height]={}
        for key,box in areas.items():
            x,y,r,b=(round(i*height/1080) for i in box)
            roi=diff[y:b,x:r]
            changed[height][key]=int((roi>12).sum())
            assert changed[height][key]>0,(key,height)
        sources[height]=[str(p) for p in paths]
    labels=["改前  MAIN986","改后  MAIN987 · 六瓣短喷嘴"]
    pair(review/"roof.jpg",*paths,labels,box=(735,252,1552,615),width=640)
    pair(review/"grey.jpg",review/"assembled.png",review/"insert.png",["装配灰模 · 近侧白盖","分离灰模 · 从口沿看六瓣"],width=450)
    board=Image.new("RGB",(972,480),(29,32,32))
    draw=ImageDraw.Draw(board);font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
    for j,(title,box) in enumerate(areas.items()):
        # Equal screen magnification in all three columns, including the partially occluded far unit.
        cx=(box[0]+box[2])//2;cy=(box[1]+box[3])//2
        crop=(cx-62,cy-35,cx+62,cy+35)
        for i,pic in enumerate(pics):
            x=j*324+2;y=i*240
            draw.text((x+8,y+6),title+"  ·  "+("MAIN986 改前","MAIN987 改后")[i],font=font,fill=(241,239,228))
            board.paste(pic.crop(crop).resize((320,181),Image.Resampling.LANCZOS),(x,y+44))
    board.save(review/"ports.jpg",quality=97,subsampling=0)
    detail=out/"detail"/dest.name
    capture=game.read(detail/"capture_summary.json")
    state=game.read(detail/"phase-110.json")
    assert state["passed"] and state["actualPackagedClient"] and not state["personalSaveAccessed"]
    assert Path(capture["mountDir"]).resolve()==(dest/"mounted").resolve()
    assert capture["localEye"]==[300,378,453] and capture["localAim"]==[397,282,331]
    assert capture["fov"]==35 and capture["samples"][0]["exposure"]==sb["exposure"]
    raw=detail/"ground.png"
    with Image.open(raw) as pic:
        assert pic.size==(1920,1080)
        pic.crop((470,205,1420,835)).convert("RGB").save(review/"detail-shipping.jpg",quality=95,subsampling=0)
    game.write(review/"check.json",dict(photos=sources,changedPixelsAbove12=changed,
               detailPhoto={"source":str(raw),"sha256":game.digest(raw)},
               launch=game.read(out/"playable.json")["launcher"],stations=game.read(out/"model/manifest.json")["stations"]))

if __name__=="__main__":main()
