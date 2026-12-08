"""Compare original Shipping frames at identical positions and expose full-size detail crops."""
import hashlib
import json
import math
import re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scope import OUT,BASE,FRONTS,POSES,part

def load(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def opened(p):
    with Image.open(p) as im:return im.convert("RGB")
out=OUT/"review"
out.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)
def plate(images,columns,name,cap=40):
    w,h=images[0][0].size
    target=Image.new("RGB",(columns*w+(columns-1)*3,(h+cap)*math.ceil(len(images)/columns)),(30,35,37))
    d=ImageDraw.Draw(target)
    for i,(im,label) in enumerate(images):
        assert im.size==(w,h)
        x=(i%columns)*(w+3);y=(i//columns)*(h+cap)
        d.text((x+11,y+3),label,fill=(239,239,235),font=font)
        target.paste(im,(x,y+cap))
    target.save(out/name,quality=95,subsampling=0,optimize=True)
rooms=("驾驶舱左舷","驾驶舱右舷","卧铺双抽屉","厨房上下柜","水与空气设备柜")
groups=((0,1),(2,3),(4,5),(6,7,8,9),(10,))
fronts=load(OUT/"geometry.json")["fronts"]
def bounds(sample,door,h):
    def values(s):return np.asarray([float(t) for t in re.findall(r"[-+]?\d+(?:\.\d+)?",s)])
    eye=values(sample["cameraLocal"])
    pitch,yaw,_=np.radians(values(sample["rotation"]))
    axis=np.array([math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)])
    rt=np.array([-math.sin(yaw),math.cos(yaw),0])
    up=np.cross(axis,rt);w=h*16//9
    focal=w/2/math.tan(math.radians(sample["fov"]/2))
    center=fronts[door]["center"];sx,sz=fronts[door]["latchWidthHeightCm"]
    v=np.array([[center[0]+i*sx/2,center[1],center[2]+j*sz/2] for i in (-1,1) for j in (-1,1)])-eye
    assert min(v@axis)>0
    xx=w/2+focal*(v@rt)/(v@axis);yy=h/2-focal*(v@up)/(v@axis)
    return [int(max(0,np.floor(xx.min()))),int(max(0,np.floor(yy.min()))),int(min(w,np.ceil(xx.max()))),int(min(h,np.ceil(yy.max())))]
def plaque_bounds(reference,box,height):
    # Both original sign plates have a dark background and bright glyphs. The
    # search windows contain only the face of the physical plaque and door paint.
    x0,y0,x1,y1=[round(v*height/720) for v in box]
    a=np.asarray(reference)[y0:y1,x0:x1].max(2)
    yy,xx=np.nonzero(a<90)
    assert len(xx)>400 and min(xx)>0 and max(xx)<a.shape[1]-1
    return [int(x0+min(xx)),int(y0+min(yy)),int(x0+max(xx)+1),int(y0+max(yy)+1)]
def crop_center(im,box,size=(510,286)):
    x=int((box[0]+box[2]-size[0])/2);y=int((box[1]+box[3]-size[1])/2)
    x=max(0,min(x,im.width-size[0]));y=max(0,min(y,im.height-size[1]))
    return im.crop((x,y,x+size[0],y+size[1]))
def main():
    shots={};coverage={}
    observer=None
    for h in (720,1080):
        dirs={s:OUT/"shipping"/s/str(h) for s in ("before","after")}
        caps={s:load(p/"captures.json") for s,p in dirs.items()}
        assert all(c["clientSha256"]==caps["after"]["clientSha256"] for c in caps.values())
        observer=caps["after"]["clientSha256"]
        keyed={s:{r["file"]:r for r in c["samples"]} for s,c in caps.items()}
        shots[str(h)]={s:c["images"] for s,c in caps.items()}
        coverage[str(h)]={}
        overview=[];details=[]
        for ix,(n,_,_) in enumerate(POSES):
            file=n+".png"
            a,b=(keyed[s][file] for s in ("before","after"))
            assert all(a[k]==b[k] for k in ("rotation","cameraLocal","fov","labels","seated"))
            assert not a["seated"]
            other_parts=set(a["lockerParts"])-set(load(OUT/"geometry.json")["assets"])
            assert all(a["lockerParts"][k]==b["lockerParts"][k] for k in other_parts)
            pictures=[opened(dirs[s]/file) for s in ("before","after")]
            assert all(i.size==(h*16//9,h) for i in pictures)
            for state in dirs:assert digest(dirs[state]/file)==caps[state]["images"][file]
            delta=np.abs(np.array(pictures[0],dtype=np.int16)-np.array(pictures[1],dtype=np.int16)).max(2)
            entries=[]
            for j in groups[ix]:
                box=bounds(b,j,h)
                x,y,xe,ye=box
                roi=delta[y:ye,x:xe]
                changed=int((roi>12).sum())
                entries.append(dict(room=FRONTS[j].room,rect=box,changedOver12=changed))
                if changed<20:print("Review limited change",h,n,FRONTS[j].room,box,changed,flush=True)
            if n in ("bunk","galley"):
                # Use the same fixed plaque box in both frames and measure the
                # horizontal gap at full resolution, independent of the model.
                roi=(308,306,472,347) if n=="bunk" else (447,98,560,132)
                item=entries[1] if n=="bunk" else entries[3]
                plaque=plaque_bounds(pictures[0],roi,h)
                installed=plaque_bounds(pictures[1],roi,h)
                latch=item["rect"]
                gap=max(latch[0]-installed[2],installed[0]-latch[2])
                assert gap>8*h/720 and max(abs(a-b) for a,b in zip(plaque,installed))<=2,(n,plaque,installed,latch)
                item["signPixels"]=installed
                item["horizontalSignClearancePixels"]=int(gap)
            coverage[str(h)][n]=entries
            if h==720:
                if ix in (0,2,3,4):
                    for im,label in zip(pictures,("改前","方案 A")):
                        overview.append((im.resize((640,360),Image.Resampling.LANCZOS),rooms[ix]+"  ·  "+label))
            if h==1080:
                foc={0:0,2:1,3:2,4:0}
                if ix in foc:
                    for im,label in zip(pictures,("改前","方案 A")):
                        sample=entries[foc[ix]]
                        details.append((crop_center(im,sample["rect"]),sample["room"]+"  ·  "+label))
                if n=="galley":
                    plate([(im.resize((960,540),Image.Resampling.LANCZOS),label) for im,label in zip(pictures,("厨房原机位  ·  改前","厨房原机位  ·  方案 A"))],2,"galley-compare.jpg")
        if overview:plate(overview,2,"cabin-arrangement.jpg")
        if details:plate(details,2,"original-scale-details.jpg")
    if (OUT/"clay/upper-end-latch.png").exists():
        plate([(opened(OUT/"clay"/(n+".png")),label) for n,label in (
            ("bunk-pair","卧铺两扇抽屉"),("galley-upper","两扇吊柜  ·  终端侧竖装"),
            ("life-box","设备柜  ·  侧视"),("upper-end-latch","终端旁窄型压柄  ·  斜视"))],2,"actual-model.jpg")
    record=dict(version=760,observerSHA256=observer,captures=shots,coverage=coverage,frontCount=len(fronts),
                usedStockOpeningBehavior=True,model=str(OUT/"K01-CabinetFronts-A.blend"),
                selectedModel=str(BASE/"geometry.json"),nativeInputs=digest(OUT/"imported-inputs.json"),
                nativeReady=digest(OUT/"native-ready.json"),nativeReopen=digest(OUT/"native-reopen.json"),
                bundleManifest=digest(OUT/"bundle/files.json"),plates={p.name:digest(p) for p in out.glob("*.jpg")})
    (OUT/"review.json").write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(coverage["720"],ensure_ascii=False),flush=True)
if __name__=="__main__":main()

