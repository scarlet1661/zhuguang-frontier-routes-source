"""Make the reviewed same-camera real-time loop and registered half-open comparison."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01LiftDeck965 import review as prev

out=prev.ev/"K01Belly966"
read=prev.read
m=Path(read(out/"selected-assets.json")["directory"])
root=out/"shipping"/m.name
dest=out/"review"
dest.mkdir(exist_ok=True)
old=next((prev.out/"shipping").glob("*/hatch"))
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)

def photo(filename):
    with Image.open(filename) as src:return src.convert("RGB")

def video():
    prev.check(root/"close")
    ref=read(old/"capture_summary.json")
    for mode in ("open","close","detail"):
        proof=read(root/mode/"phase-110.json")
        summary=read(root/mode/"capture_summary.json")
        assert proof["passed"] and proof["actualPackagedClient"] and not proof["personalSaveAccessed"]
        for k in ("binarySha256","seedSha256","localEye","localAim","fov"):
            assert summary[k]==ref[k]
        assert all(s["exposure"]==ref["samples"][0]["exposure"] for s in summary["samples"])
        assert summary["mountFilesSha256"]!=ref["mountFilesSha256"]
    op=read(root/"open/capture_summary.json")["samples"][2:]
    cl=read(root/"close/capture_summary.json")["samples"][1:]
    assert len(op)==94 and len(cl)==121 and abs(op[0]["extension"])<.0003
    assert op[-1]["extension"]>.996 and all(a["extension"]<b["extension"] for a,b in zip(op,op[1:]))
    assert all(q["parts"]==r["parts"] and q["extension"]==r["extension"] for q,r in zip(cl,ref["samples"][1:]))
    target=dest/"cover-cycle.mp4"
    args=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x764","-r","30","-i","-",
          "-an","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for group,shots,half in (("open",op,5),("close",cl,102)):
            for i,s in enumerate(shots):
                ext=s["extension"];hold=1
                if group=="open":
                    caption="盖板开启" if ext<.101 else "盖板全开，舷梯与货台展开"
                else:
                    caption="货台与舷梯收进船腹" if ext>.1 else "两扇盖板依次合拢"
                if i==half:
                    caption="半开停帧  ·  浅压筋与左端折边";hold=42
                elif group=="open" and i==0:caption="盖板关妥";hold=18
                elif i==len(shots)-1:hold=21;caption="完全展开" if group=="open" else "盖板关妥"
                frame=Image.new("RGB",(1280,764),(25,31,33));frame.paste(photo(root/group/s["file"]),(0,0))
                ImageDraw.Draw(frame).text((18,725),caption,font=font,fill="#f0f1ea")
                raw=frame.tobytes()
                for _ in range(hold):proc.stdin.write(raw)
        proc.stdin.close()
        if proc.wait():raise RuntimeError("failed to encode cycle")
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(target),"-vf","scale=960:-2","-c:v","libwebp_anim",
                    "-quality","83","-loop","0",str(dest/"cover-cycle.webp")],check=True)

def comparison():
    rect=(210,211,1010,473)
    sheet=Image.new("RGB",(800,606),(25,31,33));draw=ImageDraw.Draw(sheet)
    for j,(v,title) in enumerate(((old,"改前 · MAIN965"),(root/"close","改后 · MAIN966"))):
        draw.text((12,j*303+4),title,font=font,fill="white")
        sheet.paste(photo(v/"tick-102.png").crop(rect),(0,j*303+40))
    sheet.save(dest/"half-before-after.jpg",quality=96)
    grey=Image.new("RGB",(1000,325),(25,31,33));d=ImageDraw.Draw(grey)
    for i,(n,t) in enumerate((("grey-closed","关妥 · 从船腹看双扇"),("grey-hem","半开 · 左端收口"))):
        grey.paste(photo(dest/(n+".png")).resize((500,281),Image.Resampling.LANCZOS),(i*500,0))
        d.text((12+i*500,285),t,font=font,fill="white")
    grey.save(dest/"grey-pair.jpg",quality=93)

if __name__=="__main__":
    video()
    comparison()
