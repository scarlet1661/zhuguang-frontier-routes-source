"""Compare native observations and original Shipping pixels of the chosen liners."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parent))
from client import out,game,ev,base
from Workflow.shared_markdown import insert_before

candidate=Path(game.read(out/"selected-assets.json")["directory"])
review=out/"review"
review.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)

def strip(file,tiles,width):
    imgs=[]
    for path,box,title in tiles:
        with Image.open(path) as image:
            im=image.convert("RGB")
        if box:
            im=im.crop(box)
        im=im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS)
        imgs.append((im,title))
    canvas=Image.new("RGB",(width*len(imgs)+6*(len(imgs)-1),imgs[0][0].height+38),(23,29,31))
    draw=ImageDraw.Draw(canvas)
    for i,(im,title) in enumerate(imgs):
        x=(width+6)*i
        draw.text((x+8,3),title,font=font,fill="white")
        canvas.paste(im,(x,38))
    canvas.save(review/file)


def main():
    assert game.read(candidate/"create.json")==game.read(candidate/"reopen.json")
    receipt={}
    for h in (720,1080):
        dirs=[out/"stern"/d.name/str(h) for d in (base,candidate)]
        before,after=[game.read(d/"captures.json") for d in dirs]
        a,b=[r["samples"][0] for r in (before,after)]
        for d in dirs:
            phase=game.read(d/"phase-110.json")
            assert phase["passed"] and phase["actualPackagedClient"]
            assert not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
        assert before["clientSha256"]==after["clientSha256"]
        assert all(a[k]==b[k] for k in ("file","camera","fov","rotation","exposure","vpWidth","vpHeight"))
        assert set(a["meshParts"])==set(b["meshParts"])
        changed=[k for k in a["meshParts"] if a["meshParts"][k]!=b["meshParts"][k]]
        assert set(changed)=={"part_02515","part_02516"},changed
        pictures=[d/"stern-whole.png" for d in dirs]
        old,new=[np.asarray(Image.open(p).convert("RGB")).astype(int) for p in pictures]
        diff=np.max(abs(old-new),axis=2)
        rois=[(355,525,510,718),(692,610,905,849)]
        stats=[]
        for x,y,u,v in rois:
            x,y,u,v=(int(k*h/1080) for k in (x,y,u,v))
            oldbox,newbox=old[y:v,x:u],new[y:v,x:u]
            # Count the bright, near-white core inside each nozzle ROI.
            bright=lambda im:np.min(im,axis=2)>225
            stats.append(dict(changedOver12=int((diff[y:v,x:u]>12).sum()),
                              brightBefore=int(bright(oldbox).sum()),brightAfter=int(bright(newbox).sum())))
        assert all(s["changedOver12"]>100 for s in stats)
        receipt[h]=dict(changedRuntimeParts=changed,nozzles=stats)
        if h==1080:
            for filename,box,width in (("stern-whole-pair.jpg",None,750),("stern-crop-pair.png",(316,438,968,853),652)):
                strip(filename,[(p,box,title) for p,title in zip(pictures,("改前 · MAIN974","B · 六片固定耐热衬瓦"))],width)
    strip("liner-clay.jpg",[(review/("clay-"+key+".png"),None,title) for key,title in
         (("front","正后 · 六片衬瓦"),("oblique","尾斜 · 筒壁与衬瓦"),("separated","同件拆视 · 仅衬瓦"))],392)
    game.write(review/"verification.json",receipt)
    insert_before(ev.parents[2]/"Starship-Interior/docs/并行开发.md","## MAIN974 ·",
        "## MAIN975 · 红隼双主喷口 B 分瓣固定耐热衬瓦（隔离）\n\n"
        "- 两只主喷口原网格各增加六片固定弧瓦，每侧新增 2,112 三角，沿原轴向收在外唇之内。原生重开复核两件及材质槽。\n"
        "- 使用 MAIN974 和候选各自拍摄普通 Shipping 720p、1080p，原尾斜机位同曝光。整船、局部、三个灰模视角、逐件与像素复核见 Automation/Evidence/K01Nozzle975/review。",
        identity="## MAIN975 ·")
    print(receipt)

if __name__=="__main__":
    main()
