"""Build comparison plates from the captured originals; keep their aspect ratios."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
EVIDENCE=LAB/"Automation/Evidence"
CASE=EVIDENCE/HERE.name
OUT=CASE/"review"
OLD,NEW=[CASE/"shipping"/state/"1080" for state in ("before","after-r2")]
REFERENCE=EVIDENCE/"K01HullShellStudy/whole-assembly-study/no-exposed-hinges/boarding-side-clean.png"
FONT=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)
BG=(24,30,32)


def read(path):
    return json.loads(path.read_bytes())


def original(path):
    return Image.open(path).convert("RGB")


def board(name,items,size,cols):
    w,h=size
    dst=Image.new("RGB",(cols*(w+14)+14,((len(items)+cols-1)//cols)*(h+54)+8),BG)
    draw=ImageDraw.Draw(dst)
    for i,(label,picture) in enumerate(items):
        left=14+(i%cols)*(w+14)
        top=8+(i//cols)*(h+54)
        draw.text((left,top+1),label,font=FONT,fill=(238,236,227))
        picture=ImageOps.contain(picture,size,Image.Resampling.LANCZOS)
        dst.paste(picture,(left+(w-picture.width)//2,top+36+(h-picture.height)//2))
    dst.save(OUT/name,quality=94,subsampling=0)


def main():
    view="haven-glass.png"
    before,after=original(OLD/view),original(NEW/view)
    ref=original(REFERENCE)
    crop=(757,422,1304,687)
    board("reference-and-client.jpg",[
        ("选定原图　·　设计参考",ref.crop((685,381,1148,605))),
        ("改前　·　R7 客户端",before.crop(crop)),("改后　·　MAIN843 客户端",after.crop(crop))],(588,285),3)
    for name,image_file,caption in (("boarding-pair.jpg",view,"登船侧"),("stern-pair.jpg","stern-whole.png","尾斜")):
        board(name,[(caption+"　·　改前",original(OLD/image_file)),(caption+"　·　改后",original(NEW/image_file))],
              (838,471),2)
    board("clay-views.jpg",[(f"{txt}　·　{description}",original(OUT/f"{camera}-{kind}.png"))
           for camera,txt in [("boarding","登船侧"),("fore","前斜")]
           for kind,description in [("assembly","舷板与门框装配灰模"),("parts","同机位单看固定门框")]],(610,322),2)
    mesh=read(HERE/"model/manifest.json")
    a,b=read(OLD/"captures.json"),read(NEW/"captures.json")
    sa,sb=a["samples"][1],b["samples"][1]
    assert a["clientSha256"]==b["clientSha256"] and sa["file"]==sb["file"]==view
    data=dict(camera=sa["camera"],exposure=sa["exposure"],seed=read(NEW/"inputs.json")["seedSHA256"],
              images={p:dict(before=a["images"][p],after=b["images"][p]) for p in (view,"stern-whole.png")},
              reference=hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
              meshes={k:{"beforeTriangles":sa["meshParts"][k]["triangles"],
                         "afterTriangles":sb["meshParts"][k]["triangles"]} for k in ("part_02484","forward")},
              thresholdTopCm=mesh["stationaryThresholdTopCm"],nominalLandingSideGapCm=mesh["landingSideGapCm"],
              openingHalfWidthCm=mesh["openingHalfWidthToHeight250Cm"],installedOnDesktop=False)
    # Pixel columns on the formerly green band above the rub rail, forward of
    # the lettering. Both samples are inside the same unoccluded skin patch.
    patch=(1204,617,1216,622)
    data["lowerSheetRGB"]=dict(rect=patch,before=np.median(np.asarray(before.crop(patch)),axis=(0,1)).tolist(),
                               after=np.median(np.asarray(after.crop(patch)),axis=(0,1)).tolist())
    (OUT/"acceptance.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    print(data["lowerSheetRGB"])


if __name__=="__main__":
    main()
