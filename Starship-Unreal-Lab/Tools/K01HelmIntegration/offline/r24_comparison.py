"""Pair full camera frames only when source identities and the recorded optics match."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


ROOT=Path(__file__).resolve().parents[3]/"Automation/Evidence/K01HelmOffline/R24"
OLD=ROOT/"before"
NEW=ROOT/"renders"
LABELS={
    "whole":"舱门看全舱","rear":"回头看后隔框","overhead":"顶棚和舱灯",
    "wall":"右舷设备侧壁","seat-deck":"座椅与地台","feet":"脚舱与踏板",
    "windscreen":"风挡上梁和斜柱","stick":"右手操纵杆","joint":"除雾支座与线束",
    "wind-joint":"风挡上角压条与密封","wall-roots":"侧壁压筋与托台接点",
    "door-top":"滑门立轨与袋口","door-shoe":"门楣弯支座",
}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def compare(names,path):
    model=digest(ROOT/"K01-R24.blend")
    directory=NEW
    if read(directory/"frames.json")["sourceSHA256"]!=model:
        directory=ROOT/("renders-"+model[:12])
    before,after=read(OLD/"frames.json"),read(directory/"frames.json")
    if model!=after["sourceSHA256"] or before["sourceSHA256"]==after["sourceSHA256"]:
        raise ValueError("Incorrect model identity for comparison")
    w,h,caption=960,540,38
    canvas=Image.new("RGB",(w*2,len(names)*(h+caption)),(24,29,31))
    dr=ImageDraw.Draw(canvas)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    for i,name in enumerate(names):
        a,b=before["frames"][name],after["frames"][name]
        if any(a[k]!=b[k] for k in ("eye","aim","fov")):
            raise ValueError("Different cameras: "+name)
        for j,(folder,tag,frame) in enumerate(((OLD,"R23 改前",a),(directory,"R24 改后",b))):
            src=folder/(name+".png")
            if digest(src)!=frame["sha256"]:
                raise ValueError("Different source render: "+str(src))
            x,y=j*w,i*(h+caption)
            with Image.open(src) as img:
                if img.size!=(1920,1080):
                    raise ValueError("Expected the full 1080p frame")
                canvas.paste(img.convert("RGB").resize((w,h),Image.Resampling.LANCZOS),(x,y+caption))
            dr.text((x+12,y+5),f"{tag}　{LABELS[name]}　·　离线渲染",font=font,fill=(224,230,225))
    canvas.save(path,quality=94,subsampling=0)


def verified_shipping():
    native=ROOT.parents[1]/"K01HelmIntegration/native-r24"
    report=read(native/"isolated-shipping.json")
    cfg=read(native/"cooked.json")
    clearance=read(ROOT/"clearance.json")
    seams=read(ROOT/"clearance-contact-closeout.json")
    if (not report["passed"] or report["desktopInstalled"] or report["testAssembly"]!="A"
            or cfg["source"]!=digest(ROOT/"K01-R24.blend") or report["geometry"]!=cfg["glbSHA256"]
            or clearance["candidateGLB"]!=cfg["glbSHA256"] or clearance["modelSHA256"]!=cfg["source"]
            or clearance["confirmedOrUnresolvedBlockers"] or seams["confirmedOrUnresolvedBlockers"]
            or seams["finalAuditSHA256"]!=digest(ROOT/"clearance.json")):
        raise ValueError("Different native capture")
    photos=native/report["cameraFolder"]/"haven/1080"
    return native,photos,report["captures"]["1080"]["images"]


def shipping_views():
    """Resolve the actually selected camera folder; reject a stale private cook or stale still."""
    _,photos,images=verified_shipping()
    names=("whole","rear","wall","feet")
    w,h=960,540
    canvas=Image.new("RGB",(2*w,2*(h+38)),(24,29,31))
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)
    for i,name in enumerate(names):
        path=photos/(name+".png")
        if digest(path)!=images[name+".png"]:
            raise ValueError(("Different client frame",name))
        x=(i%2)*w
        y=(i//2)*(h+38)
        with Image.open(path) as img:
            if img.size!=(1920,1080):
                raise ValueError(("Unexpected client resolution",name))
            canvas.paste(img.convert("RGB").resize((w,h),Image.Resampling.LANCZOS),(x,y+38))
        draw.text((x+12,y+5),"R24 A　"+LABELS[name]+"　·　普通客户端隔离实拍",font=font,fill=(224,230,225))
    canvas.save(ROOT/"shipping-room.jpg",quality=95,subsampling=0)


if __name__=="__main__":
    if sys.argv[1:] == ["shipping"]:
        shipping_views()
    else:
        compare(sys.argv[2:],ROOT/sys.argv[1])
