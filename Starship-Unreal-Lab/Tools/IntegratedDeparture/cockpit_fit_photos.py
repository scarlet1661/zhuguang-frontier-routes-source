"""Make review plates from signed, same-camera Shipping captures at original pixel scale."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib
import json

root=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmIntegration"
dst=root/"craft-r14"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",26)
label=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
evidence={}


def photo(folder,name,rect):
    p=folder/(name+".png")
    shot=next(s for s in json.loads((folder/"phase-108.json").read_bytes())["presentationMetrics"]["samples"] if s["view"]==name)
    digest=hashlib.sha256(p.read_bytes()).hexdigest()
    if folder.parents[1]==root.parent/"IntegratedDeparture/desktop-smoke-r17":
        capture=json.loads((folder.parents[1]/"receipt.json").read_bytes())
        assert capture["passed"] and Path(capture["image"])==p and digest==capture["imageSHA256"]
    else:
        camera=json.loads((folder/"player-camera.json").read_bytes())
        assert digest==camera["screenshots"][p.name]
    with Image.open(p) as im:
        out=im.crop(rect).convert("RGB")
    evidence[str(p)]={"sha256":digest,"crop":rect}
    return out,[shot[k] for k in ("eye","rotation","fov","seated","dock","cruise")]


def plate(filename, rows, side=740, current=None):
    if current is None:current=dst/"r14/haven/1080"
    height=sum(round((rect[3]-rect[1])*side/(rect[2]-rect[0]))+51 for title,folder,name,rect in rows)
    image=Image.new("RGB",(side*2+18,height+43),(23,31,34))
    d=ImageDraw.Draw(image);d.text((12,8),"改前 · 普通客户端",font=font,fill="white")
    d.text((side+24,8),"改后 · 同机位 / 同曝光",font=font,fill="white")
    y=43
    for title,folder,name,rect in rows:
        a,view=photo(folder,name,rect)
        b,after=photo(current,name,rect)
        assert view==after
        d.text((10,y+4),title,font=label,fill=(197,213,215));y+=37
        h=round(a.height*side/a.width)
        for x,im in ((0,a),(side+18,b)):
            image.paste(im.resize((side,h),Image.Resampling.LANCZOS),(x,y))
        y+=h+14
    image.save(dst/filename,quality=94,subsampling=0)


if __name__=="__main__":
    import sys
    if "--casting" in sys.argv or "--desktop-casting" in sys.argv:
        final=root/"craft-r17"
        earlier=root/"craft-r15/shipping/haven/1080"
        desktop="--desktop-casting" in sys.argv
        output=(root.parent/"IntegratedDeparture/desktop-smoke-r17") if desktop else final
        current=output/"haven/1080" if desktop else final/"shipping/haven/1080"
        plate(output/"casting-rubber-same-camera.jpg",[
            ("除雾搁板靠副屏一端",earlier,"demist-service-clean",(1180,485,1910,1065)),
            ("橡胶端头压在浅色铸件上的位置",earlier,"demist-service-clean",(1600,864,1810,1032))],
              side=560,current=current)
        (output/"review-crop-origins.json").write_text(json.dumps(evidence,indent=2),encoding="utf8")
        sys.exit()
    if "--final-seam" in sys.argv:
        final=root/"craft-r16"
        current=final/"shipping/haven/1080"
        plate(final/"starboard-original-to-final.jpg",[
            ("右副屏、窗柱与侧台接合处",root/"craft-r13/r12/front/haven/1080",
             "starboard-screen-pillar",(450,90,1590,1010))],current=current)
        plate(final/"port-console-seam.jpg",[
            ("左侧副屏至窗柱 · 驾驶员视角",dst/"r14/haven/1080",
             "port-screen-pillar",(570,250,1510,935)),
            ("翻边与侧台相接处 · 同一原帧局部",dst/"r14/haven/1080",
             "port-screen-pillar",(1090,535,1280,805))],
             side=515,current=current)
        plate(final/"side-liners-final.jpg",[
            ("从座位向左看",root/"craft-r12/panorama/haven/1080",
             "look-port",(1110,665,1780,1015)),
            ("从座位向右看",root/"craft-r12/panorama/haven/1080",
             "look-starboard",(415,602,1085,952))],current=final/"sidewalls/haven/1080")
        (final/"review-crop-origins.json").write_text(json.dumps(evidence,indent=2),encoding="utf8")
        sys.exit()
    if "--final-ends" in sys.argv:
        final=root/"craft-r15"
        plate(final/"instrument-joints-final.jpg",[
            ("除雾搁板下沿、胶靴和铸件收口",root/"craft-r10/shipping/helm/haven/1080",
             "demist-service-clean",(1045,495,1900,1055)),
            ("左副屏内边与线槽支承",dst/"r13/haven/1080",
             "port-brow-end",(274,220,1144,688))],current=final/"shipping/haven/1080")
        plate(final/"demist-r14-r15.jpg",[("挡光眉 · 橡胶端部",dst/"r14/haven/1080",
             "demist-service-clean",(1510,490,1880,1030))],side=555,current=final/"shipping/haven/1080")
        (final/"review-crop-origins.json").write_text(json.dumps(evidence,indent=2),encoding="utf8")
        sys.exit()
    plate("starboard-same-camera.jpg",[("右副屏外侧至窗柱",root/"craft-r13/r12/front/haven/1080",
        "starboard-screen-pillar",(450,90,1590,1010))])
    plate("demist-and-lcd-close.jpg",[
        ("除雾搁板下缘与白色铸件上的黑尖",root/"craft-r10/shipping/helm/haven/1080",
         "demist-service-clean",(1045,596,1900,1055)),
        ("左副屏内边与线槽支承",dst/"r13/haven/1080","port-brow-end",(274,220,1144,688))])
    plate("side-liners-close.jpg",[
        ("左侧操纵台内衬与防擦条",root/"craft-r12/panorama/haven/1080","look-port",(1110,665,1780,1015)),
        ("右侧操纵台内衬与防擦条",root/"craft-r12/panorama/haven/1080","look-starboard",(415,602,1085,952))])
    (dst/"review-crop-origins.json").write_text(json.dumps(evidence,indent=2),encoding="utf8")

