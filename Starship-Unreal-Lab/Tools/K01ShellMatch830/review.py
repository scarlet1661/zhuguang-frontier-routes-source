"""Publish the selected concept and both real client frames with matching framing."""
from pathlib import Path
import hashlib
import json
from PIL import Image,ImageDraw,ImageFont
import numpy as np

lab=Path(__file__).resolve().parents[2]
evidence=lab/"Automation/Evidence";root=evidence/"K01ShellMatch830"
out=root/"review";out.mkdir(exist_ok=True)
old=evidence/"K01WholeShell829/shipping/after/1080";new=root/"shipping/after/1080"
ref=evidence/"K01HullShellStudy/whole-assembly-study/no-exposed-hinges/boarding-side-clean.png"
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref_image=Image.open(ref).convert("RGB").resize((1920,1080),Image.Resampling.LANCZOS)
frames=[read(p/"captures.json") for p in (old,new)]
receipt={}
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)

def board(name,images,box):
    w=box[2]-box[0];h=box[3]-box[1]
    image=Image.new("RGB",(w,len(images)*(h+36)),(26,29,31));pen=ImageDraw.Draw(image)
    for i,(label,src) in enumerate(images):
        offset=i*(h+36)
        pen.text((12,offset+2),label,font=font,fill=(235,238,233))
        image.paste(src.crop(box),(0,offset+36))
    image.save(out/(name+".jpg"),quality=95,subsampling=0)

for a,b in zip(frames[0]["samples"],frames[1]["samples"],strict=True):
    name=a["file"]
    assert all(a[k]==b[k] for k in ("file","camera","rotation","fov","exposure","external"))
    for p,meta in zip((old,new),frames):
        assert sha(p/name)==meta["images"][name]
    prior,after=(Image.open(p/name).convert("RGB") for p in (old,new))
    assert prior.size==after.size==(1920,1080)
    if name=="haven-glass.png":
        box=(360,365,1590,787)
        board("boarding-reference-and-shipping",[("选定原图　·　设计参考",ref_image),
              ("上一版　·　MAIN829 客户端实拍",prior),("本轮　·　MAIN830 客户端实拍",after)],box)
        board("shoulder-detail",[("选定原图　·　动力肩至登船口",ref_image),
               ("本轮实拍　·　同区域原大裁切",after)],(390,396,995,728))
    else:
        box=(302,401,1295,885)
        board("stern-shipping",[("上一版　·　MAIN829 客户端实拍",prior),
                                ("本轮　·　MAIN830 客户端实拍",after)],box)
    change=np.max(np.abs(np.asarray(after,dtype=np.int16)-np.asarray(prior,dtype=np.int16)),axis=2)
    receipt[name]=dict(camera=a["camera"],rotation=a["rotation"],fov=a["fov"],exposure=a["exposure"],
                       before=frames[0]["images"][name],after=frames[1]["images"][name],
                       changedOver12InsideCrop=int((change[box[1]:box[3],box[0]:box[2]]>12).sum()))
phase=read(new/"phase-110.json")
assets=Path(read(new/"inputs.json")["assets"])
play=read(root/"playable.json")
assert phase["actualPackagedClient"] and not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
assert play["binarySha256"]==frames[1]["clientSha256"] and Path(play["launcher"]).is_file()
assert not play["installedOnDesktop"]
small=new.parent/"720"
small_manifest=read(small/"captures.json")
assert read(small/"inputs.json")==read(new/"inputs.json")
assert small_manifest["clientSha256"]==frames[1]["clientSha256"]
for sample,large in zip(small_manifest["samples"],frames[1]["samples"],strict=True):
    assert all(sample[k]==large[k] for k in ("file","camera","rotation","fov","exposure"))
    png=small/sample["file"]
    with Image.open(png) as shot:
        assert shot.size==(1280,720)
    assert sha(png)==small_manifest["images"][png.name]
report=dict(cameras=receipt,referenceSHA256=sha(ref),sourceMeshes={n:v["sha256"] for n,v in read(assets/"parts.json").items()},
            nativeTriangles={n:v["triangles"] for n,v in read(assets/"reopen.json").items()},
            additional720p=small_manifest["images"],baseline1080p=str(old),shipping1080p=str(new),shipping720p=str(small),
            launcher=play["launcher"],ordinaryShipping=True,isolated=True,personalSaveAccessed=False)
(out/"acceptance.json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
