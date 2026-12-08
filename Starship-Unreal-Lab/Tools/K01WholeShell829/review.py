"""Lay out unretouched, registered Shipping images. UTF-8 labels sit outside the images."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
import numpy as np

root=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01WholeShell829"
before=root/"shipping/before/1080"
after=root/"shipping/after/1080"
out=root/"review"
out.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",26)
read=lambda p:json.loads(p.read_bytes())
old,new=read(before/"captures.json"),read(after/"captures.json")
if old["clientSha256"]!=new["clientSha256"]:
    # The two retired cargo-cover labels only exist in the new asset branch.
    # Reuse the original photographs after proving that all baseline code is identical.
    title="WayfarerRuntime/Private/WayfarerExteriorPresentation411.h"
    old_build=read(before/"build-before.json")
    new_build=read(root/"observer/build.json")
    assert (old_build["sha256"],new_build["sha256"])==(old["clientSha256"],new["clientSha256"])
    old_sources=old_build["sourceHashes"].copy(); new_sources=new_build["sourceHashes"].copy()
    old_sources.pop(title); new_sources.pop(title)
    assert old_sources==new_sources
    def baseline_code(path):
        code=path.read_text(encoding="utf8")
        private='    if (FPackageName::DoesPackageExist(TEXT("/Game/K01WholeShell829/Meshes/part_02484"))) {'
        tail='    UE_LOG(LogTemp,Display,TEXT("K01 exterior: MAIN588'
        start=code.index(private)
        return code[:start]+code[code.index(tail,start):]
    assert baseline_code(before/"baseline-presentation.h")==baseline_code(root/"observer/WayfarerExteriorPresentation411.h")
items={}
for a,b in zip(old["samples"],new["samples"],strict=True):
    name=a["file"]
    assert all(a[k]==b[k] for k in ("file","camera","rotation","fov","exposure","external"))
    img1,img2=(Image.open(path/name).convert("RGB") for path in (before,after))
    assert img1.size==img2.size==(1920,1080)
    # Both crops come from the baseline framing, in pixels of the 1080p original.
    box=(305,270,1650,905) if name=="haven-glass.png" else (288,382,1328,873)
    x,y,r,h=box
    panel=Image.new("RGB",(r-x,2*(h-y+48)),(26,32,34))
    pen=ImageDraw.Draw(panel)
    for i,(img,label) in enumerate(((img1,"改前  ·  MAIN828"),(img2,"改后  ·  隔离客户端"))):
        top=i*(h-y+48)
        pen.text((12,top+5),label,font=font,fill=(240,242,236))
        panel.paste(img.crop(box),(0,top+48))
    panel.save(out/name.replace(".png","-pair.jpg"),quality=96,subsampling=0)
    delta=np.abs(np.asarray(img1,dtype=np.int16)-np.asarray(img2,dtype=np.int16)).max(axis=2)
    items[name]=dict(camera=a["camera"],rotation=a["rotation"],hfov=a["fov"],exposure=a["exposure"],
                     before=old["images"][name],after=new["images"][name],crop=box,
                     changedInCropAbove12=int((delta[y:h,x:r]>12).sum()))
(out/"cameras.json").write_text(json.dumps(items,indent=2),encoding="utf8")
playable=read(root/"playable.json")
assets=Path(read(after/"inputs.json")["assets"])
phase=read(after/"phase-110.json")
assert playable["installedOnDesktop"] is False and Path(playable["launcher"]).is_file()
assert playable["binarySha256"]==new["clientSha256"] and phase["actualPackagedClient"]
result={"baseline":"MAIN828 isolated","desktopInstalled":False,"normalClient":True,
        "captures":items,"isolatedLauncher":playable["launcher"],
        "geometry":{n:r["triangles"] for n,r in read(assets/"reopen.json").items()},
        "modelGreyViews":"grey-assembly.jpg","privateSave":playable["isolatedSave"],
        "personalSaveAccessed":phase["personalSaveAccessed"]}
(out/"acceptance.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
