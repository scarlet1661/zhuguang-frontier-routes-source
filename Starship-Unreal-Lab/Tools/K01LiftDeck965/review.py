"""Check the rendered stroke and make native-frame clips for the player."""
from pathlib import Path
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ev=Path(__file__).resolve().parents[2]/"Automation/Evidence"
out=ev/"K01LiftDeck965"
read=lambda p:json.loads(p.read_bytes())
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)


def label(ext):
    for low,text in ((.937,"内门折下"),(.856,"空台升起"),(.784,"两侧支架放平"),
                     (.676,"货台沿导轨滑入"),(.604,"货台在船腹内归位"),
                     (.1,"舷梯折叠并滑入"),(.0,"两扇船腹盖板合拢")):
        if ext>low:return text
    return "盖板关妥"


def check(view):
    proof=read(view/"phase-110.json")
    assert proof["passed"] and proof["actualPackagedClient"] and not proof["personalSaveAccessed"]
    pm=proof["presentationMetrics"]
    assert pm["normalSessionUnchanged"]
    shots=pm["samples"][1:]
    rows=[r for r in pm["checks382"] if "stowFrame" in r]
    assert [r["stowFrame"] for r in rows]==list(range(121))
    vs=[s["extension"] for s in shots]
    assert all(vs[i]>vs[i+1] for i in range(120)) and abs(vs[-1])<1e-5
    assert all(s["camera"]==shots[0]["camera"] and s["rotation"]==shots[0]["rotation"] for s in shots)
    for k in rows[0]["tracked"]:
        items=[r["tracked"][k] for r in rows]
        assert all(q["asset"]==items[0]["asset"] and q["visible"] for q in items),k
    def trajectory(k):
        return np.array([[r["tracked"][k][a] for a in ("x","y","z","roll")] for r in rows])
    close={}
    for k in ("part_00695","part_00710"):
        ang=trajectory(k)[:,3]
        mov=np.where(np.abs(np.diff(ang))>1.e-4)[0]
        assert len(mov)>20 and abs(abs(ang[-1]-ang[0])-34)<.02,(k,ang)
        close[k]=[int(mov[0]+1),int(mov[-1]+1)]
    first=min(r[0] for r in close.values())
    for k in ("part_00494","part_00534","part_00540","part_00409"):
        assert abs(trajectory(k)[first:]-trajectory(k)[-1]).max()<.01,k
    return shots,close


def video(view,frames,shots,path,fps):
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x756",
         "-r",str(fps),"-i","-","-an","-c:v","libx264","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for j,i in enumerate(frames):
            with Image.open(view/shots[i]["file"]) as pic:
                img=Image.new("RGB",(1280,756),(26,31,32));img.paste(pic,(0,0))
            title=label(shots[i]["extension"])
            ImageDraw.Draw(img).text((14,721),title,font=font,fill="#eeefe9")
            data=img.tobytes()
            for _ in range(1+(int(.6*fps) if j in (0,len(frames)-1) else 0)):
                proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait():raise RuntimeError("Video encoding failed")
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(path),"-vf","scale=832:-2","-c:v","libwebp_anim",
                    "-quality","80","-loop","0",str(path.with_suffix(".webp"))],check=True)


def run():
    root=out/"shipping"/read(out/"observer/build.json")["sha256"][:12]
    dest=out/"review";dest.mkdir(exist_ok=True)
    for view,name,frames,fps in (("belly","stow",range(121),30),("hatch","closing",range(78,121),15)):
        shots,angles=check(root/view)
        video(root/view,frames,shots,dest/(name+".mp4"),fps)
        print(view,angles,flush=True)
    (dest/"motion.json").write_text(json.dumps(dict(coverFrameRanges=angles,frames=121,sourceHz=60,filmFps=30),indent=2))

if __name__=="__main__":run()
